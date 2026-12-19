// SPDX-License-Identifier: MIT
// The camera of the JC1060P470C-I-W-Y: an OmniVision OV02C10 on the ESP32-P4's MIPI-CSI, through
// ESP-IDF's drivers (CSI controller, ISP, PPA) and the sensor driver of modules/esp_camera/
// cac_camera/ov02c10. No esp_video and no binary library of Espressif.
//
//   import camera, jc1060
//   cam = camera.Camera(jc1060.i2c())       # the board's I2C(0), shared with touch and codec
//   img = cam.snapshot(640, 360)            # the latest frame, scaled: RGB565, a memoryview
//   cam.frames                              # frames received so far
//   cam.exposure(), cam.gain()              # read, or set and turn the auto exposure off
//   cam.auto(True)                          # auto exposure and white balance (the default)
//   cam.close()                             # or a soft reset
//
// The sensor streams RAW10 into the CSI controller; the ISP makes RGB565 (demosaic, white
// balance gains, a gamma curve) into one of three frame buffers in PSRAM. snapshot() takes the
// latest complete frame, which the controller does not write while it is being read, and has the
// PPA scale it into one output buffer: the memoryview stays valid until the next snapshot() or
// close(). The auto exposure and the gray-world white balance run in snapshot(), from that image.
#include <math.h>
#include <string.h>

#include "py/runtime.h"
#include "py/mphal.h"
#include "extmod/modmachine.h"

#include "driver/i2c_master.h"
#include "driver/isp.h"
#include "driver/ppa.h"
#include "esp_attr.h"
#include "esp_cache.h"
#include "esp_cam_ctlr.h"
#include "esp_cam_ctlr_csi.h"
#include "esp_cam_sensor.h"
#include "esp_heap_caps.h"
#include "esp_ldo_regulator.h"
#include "esp_sccb_i2c.h"
#include "esp_sccb_intf.h"
#include "freertos/FreeRTOS.h"
#include "ov02c10.h"

// MicroPython's machine.I2C object on the ESP32 with ESP-IDF >= 5.5.2 (ports/esp32/machine_i2c.c,
// MICROPY_HW_ESP_NEW_I2C_DRIVER): the camera adds its SCCB device to the same bus.
typedef struct {
    mp_obj_base_t base;
    i2c_master_bus_handle_t bus_handle;
    i2c_master_dev_handle_t dev_handle;
    uint8_t port : 8;
    gpio_num_t scl : 8;
    gpio_num_t sda : 8;
    uint32_t freq;
    uint32_t timeout_us;
} cam_machine_i2c_t;

#define NBUF 3
#define MIPI_LDO_CHAN 3      // the D-PHY supply, shared with the panel (esp_dsi)
#define MIPI_LDO_MV 2500
#define SCCB_HZ 400000
#define AE_TARGET 80         // mean luma, 0-255, of a well exposed frame (110 looked too bright)
#define BLACK_LEVEL 16       // the OV02C10's black level, 64 of 1023, in the ISP's 8 bits

typedef struct _camera_obj_t {
    mp_obj_base_t base;
    bool open;
    esp_sccb_io_handle_t sccb;
    esp_cam_sensor_device_t *sensor;
    esp_ldo_channel_handle_t ldo;
    esp_cam_ctlr_handle_t csi;
    isp_proc_handle_t isp;
    ppa_client_handle_t ppa;
    uint8_t *fb[NBUF];
    size_t fb_len;
    uint16_t width, height;
    volatile int filling, latest, reading;
    volatile uint32_t frames;
    portMUX_TYPE lock;
    uint8_t *out;
    size_t out_cap;
    // exposure (sensor lines) and gain (index into the sensor's table), and their limits
    uint32_t exp, exp_min, exp_max, gain, gain_max;
    bool ae, awb;
    uint32_t wb_r, wb_b;     // Q8 white balance gains of red and blue (green is 256)
} camera_obj_t;

static camera_obj_t *camera_active;

// The ISP takes one pixel a clock and the sensor sends them in bursts, faster than 80 MHz on one
// lane at 1920x1080 and faster than 160 MHz on two: then the ISP's FIFO overflows, with an error
// interrupt each time, and the interrupt watchdog restarts the chip.
#define ISP_HZ (240 * 1000 * 1000)

static void check(esp_err_t err, const char *what) {
    if (err != ESP_OK) {
        mp_raise_msg_varg(&mp_type_OSError, MP_ERROR_TEXT("camera: %s: %s"), what, esp_err_to_name(err));
    }
}

static bool IRAM_ATTR on_get_new_trans(esp_cam_ctlr_handle_t h, esp_cam_ctlr_trans_t *trans, void *arg) {
    camera_obj_t *self = arg;
    portENTER_CRITICAL_ISR(&self->lock);
    // ESP-IDF asks for the next buffer before it reports the frame that just ended
    // (on_trans_finished): that frame is the latest from here on. Without this the buffer was
    // given again, filled twice in a row, and snapshot() read it half of the time while it was
    // being written.
    if (self->filling >= 0) {
        self->latest = self->filling;
    }
    int i = 0;
    while (i == self->latest || i == self->reading) {
        i++;
    }
    self->filling = i;
    portEXIT_CRITICAL_ISR(&self->lock);
    trans->buffer = self->fb[i];
    trans->buflen = self->fb_len;
    return false;
}

static bool IRAM_ATTR on_trans_finished(esp_cam_ctlr_handle_t h, esp_cam_ctlr_trans_t *trans, void *arg) {
    camera_obj_t *self = arg;
    portENTER_CRITICAL_ISR(&self->lock);
    for (int i = 0; i < NBUF; i++) {
        if (trans->buffer == self->fb[i]) {
            self->latest = i;
        }
    }
    self->frames++;
    portEXIT_CRITICAL_ISR(&self->lock);
    return false;
}

static uint32_t gamma_curve(uint32_t x) {
    // 1/2.2, the display's: the sensor's RAW is linear
    if (x >= 256) {
        return 256;
    }
    uint32_t y = (uint32_t)(256.0f * powf(x / 256.0f, 1.0f / 2.2f));
    return y > 255 ? 255 : y;
}

static void camera_close(camera_obj_t *self) {
    if (!self->open) {
        return;
    }
    self->open = false;
    if (self->csi) {
        esp_cam_ctlr_stop(self->csi);
        esp_cam_ctlr_disable(self->csi);
        esp_cam_ctlr_del(self->csi);
        self->csi = NULL;
    }
    if (self->isp) {
        esp_isp_disable(self->isp);
        esp_isp_del_processor(self->isp);
        self->isp = NULL;
    }
    if (self->sensor) {
        int off = 0;
        esp_cam_sensor_ioctl(self->sensor, ESP_CAM_SENSOR_IOC_S_STREAM, &off);
        esp_cam_sensor_del_dev(self->sensor);
        self->sensor = NULL;
    }
    if (self->sccb) {
        esp_sccb_del_i2c_io(self->sccb);
        self->sccb = NULL;
    }
    if (self->ppa) {
        ppa_unregister_client(self->ppa);
        self->ppa = NULL;
    }
    if (self->ldo) {
        esp_ldo_release_channel(self->ldo);
        self->ldo = NULL;
    }
    for (int i = 0; i < NBUF; i++) {
        heap_caps_free(self->fb[i]);
        self->fb[i] = NULL;
    }
    heap_caps_free(self->out);
    self->out = NULL;
    self->out_cap = 0;
    if (camera_active == self) {
        camera_active = NULL;
    }
}

// What the user asks for raises when the sensor does not take it. The automatic adjustment does
// not: the next snapshot() tries again.
static esp_err_t set_exposure(camera_obj_t *self) {
    esp_err_t err = esp_cam_sensor_set_para_value(self->sensor, ESP_CAM_SENSOR_EXPOSURE_VAL, &self->exp, sizeof(self->exp));
    if (err == ESP_OK) {
        err = esp_cam_sensor_set_para_value(self->sensor, ESP_CAM_SENSOR_GAIN, &self->gain, sizeof(self->gain));
    }
    return err;
}

static void set_wb(camera_obj_t *self) {
    isp_wbg_gain_t g = { .gain_r = self->wb_r, .gain_g = 256, .gain_b = self->wb_b };
    esp_isp_wbg_set_wb_gain(self->isp, g);
}

// Camera(i2c, format=0): format 0 is 1288x728 (1 lane), 1 is 1920x1080 (1 lane), 2 is
// 1920x1080 (2 lanes), as the sensor driver lists them.
static mp_obj_t camera_make_new(const mp_obj_type_t *type, size_t n_args, size_t n_kw, const mp_obj_t *all_args) {
    enum { ARG_i2c, ARG_format };
    static const mp_arg_t allowed_args[] = {
        { MP_QSTR_i2c, MP_ARG_REQUIRED | MP_ARG_OBJ, {.u_obj = MP_OBJ_NULL} },
        { MP_QSTR_format, MP_ARG_INT, {.u_int = 0} },
    };
    mp_arg_val_t args[MP_ARRAY_SIZE(allowed_args)];
    mp_arg_parse_all_kw_array(n_args, n_kw, all_args, MP_ARRAY_SIZE(allowed_args), allowed_args, args);
    if (!mp_obj_is_type(args[ARG_i2c].u_obj, &machine_i2c_type)) {
        mp_raise_TypeError(MP_ERROR_TEXT("camera: i2c must be a machine.I2C (the controller)"));
    }
    cam_machine_i2c_t *i2c = MP_OBJ_TO_PTR(args[ARG_i2c].u_obj);
    if (i2c->bus_handle == NULL) {
        mp_raise_ValueError(MP_ERROR_TEXT("camera: the I2C bus is not set up"));
    }
    if (camera_active) {
        camera_close(camera_active);  // one camera: a new object takes it over
    }

    camera_obj_t *self = mp_obj_malloc_with_finaliser(camera_obj_t, type);
    memset((uint8_t *)self + sizeof(mp_obj_base_t), 0, sizeof(*self) - sizeof(mp_obj_base_t));
    self->lock = (portMUX_TYPE)portMUX_INITIALIZER_UNLOCKED;
    self->latest = self->reading = self->filling = -1;
    self->open = true;
    self->ae = self->awb = true;
    self->wb_r = self->wb_b = 256;
    camera_active = self;

    nlr_buf_t nlr;
    if (nlr_push(&nlr) == 0) {
        // The sensor, on the shared bus.
        sccb_i2c_config_t sccb_cfg = {
            .scl_speed_hz = SCCB_HZ,
            .device_address = OV02C10_SCCB_ADDR,
            .dev_addr_length = I2C_ADDR_BIT_LEN_7,
        };
        check(sccb_new_i2c_io(i2c->bus_handle, &sccb_cfg, &self->sccb), "SCCB");
        esp_cam_sensor_config_t sensor_cfg = {
            .sccb_handle = self->sccb,
            .reset_pin = -1,
            .pwdn_pin = -1,
            .xclk_pin = -1,
            .sensor_port = ESP_CAM_SENSOR_MIPI_CSI,
        };
        self->sensor = ov02c10_detect(&sensor_cfg);
        if (self->sensor == NULL) {
            mp_raise_msg(&mp_type_OSError, MP_ERROR_TEXT("camera: no OV02C10 at 0x36"));
        }
        esp_cam_sensor_format_array_t fmts = {0};
        check(esp_cam_sensor_query_format(self->sensor, &fmts), "formats");
        mp_int_t f = args[ARG_format].u_int;
        if (f < 0 || f >= (mp_int_t)fmts.count) {
            mp_raise_ValueError(MP_ERROR_TEXT("camera: no such format"));
        }
        const esp_cam_sensor_format_t *fmt = &fmts.format_array[f];
        check(esp_cam_sensor_set_format(self->sensor, fmt), "format");
        self->width = fmt->width;
        self->height = fmt->height;

        // Exposure and gain: their ranges, and the format's defaults.
        esp_cam_sensor_param_desc_t d = { .id = ESP_CAM_SENSOR_EXPOSURE_VAL };
        check(esp_cam_sensor_query_para_desc(self->sensor, &d), "exposure range");
        self->exp_min = d.number.minimum;
        self->exp_max = d.number.maximum;
        self->exp = d.default_value;
        d = (esp_cam_sensor_param_desc_t) { .id = ESP_CAM_SENSOR_GAIN };
        check(esp_cam_sensor_query_para_desc(self->sensor, &d), "gain range");
        self->gain_max = d.enumeration.count ? d.enumeration.count - 1 : 0;
        self->gain = d.default_value;

        // The D-PHY's supply: the panel has it already, at the same voltage.
        esp_ldo_channel_config_t ldo_cfg = { .chan_id = MIPI_LDO_CHAN, .voltage_mv = MIPI_LDO_MV };
        check(esp_ldo_acquire_channel(&ldo_cfg, &self->ldo), "D-PHY supply");

        // Three RGB565 frames in PSRAM.
        self->fb_len = (size_t)self->width * self->height * 2;
        for (int i = 0; i < NBUF; i++) {
            self->fb[i] = heap_caps_aligned_calloc(128, 1, self->fb_len, MALLOC_CAP_SPIRAM);
            if (self->fb[i] == NULL) {
                mp_raise_msg(&mp_type_MemoryError, MP_ERROR_TEXT("camera: no PSRAM for the frames"));
            }
        }

        esp_cam_ctlr_csi_config_t csi_cfg = {
            .ctlr_id = 0,
            .h_res = self->width,
            .v_res = self->height,
            .lane_bit_rate_mbps = fmt->mipi_info.mipi_clk / 1000000,
            .input_data_color_type = CAM_CTLR_COLOR_RAW10,
            .output_data_color_type = CAM_CTLR_COLOR_RGB565,
            .data_lane_num = fmt->mipi_info.lane_num,
            .byte_swap_en = false,
            .queue_items = 1,
            .bk_buffer_dis = 1,
        };
        check(esp_cam_new_csi_ctlr(&csi_cfg, &self->csi), "CSI");
        esp_cam_ctlr_evt_cbs_t cbs = {
            .on_get_new_trans = on_get_new_trans,
            .on_trans_finished = on_trans_finished,
        };
        check(esp_cam_ctlr_register_event_callbacks(self->csi, &cbs, self), "CSI callbacks");
        check(esp_cam_ctlr_enable(self->csi), "CSI enable");

        color_raw_element_order_t bayer = COLOR_RAW_ELEMENT_ORDER_GBRG;
        if (fmt->isp_info) {
            static const color_raw_element_order_t orders[] = {
                [ESP_CAM_SENSOR_BAYER_RGGB] = COLOR_RAW_ELEMENT_ORDER_RGGB,
                [ESP_CAM_SENSOR_BAYER_GRBG] = COLOR_RAW_ELEMENT_ORDER_GRBG,
                [ESP_CAM_SENSOR_BAYER_GBRG] = COLOR_RAW_ELEMENT_ORDER_GBRG,
                [ESP_CAM_SENSOR_BAYER_BGGR] = COLOR_RAW_ELEMENT_ORDER_BGGR,
            };
            bayer = orders[fmt->isp_info->isp_v1_info.bayer_type];
        }
        esp_isp_processor_cfg_t isp_cfg = {
            .clk_src = ISP_CLK_SRC_PLL240,
            .clk_hz = ISP_HZ,
            .input_data_source = ISP_INPUT_DATA_SOURCE_CSI,
            .input_data_color_type = ISP_COLOR_RAW10,
            .output_data_color_type = ISP_COLOR_RGB565,
            .has_line_start_packet = fmt->mipi_info.line_sync_en,
            .has_line_end_packet = fmt->mipi_info.line_sync_en,
            .h_res = self->width,
            .v_res = self->height,
            .bayer_order = bayer,
        };
        check(esp_isp_new_processor(&isp_cfg, &self->isp), "ISP");
        // Gains written at once, not at the next frame: before the stream starts there is no
        // frame, and a second write would be refused ("failed to update wbg shadow register").
        esp_isp_wbg_config_t wbg_cfg = { .flags.update_once_configured = 1 };
        check(esp_isp_wbg_configure(self->isp, &wbg_cfg), "white balance");
        check(esp_isp_wbg_enable(self->isp), "white balance enable");
        // Black level: without it the blacks are gray and the picture looks washed out.
        esp_isp_blc_config_t blc_cfg = {
            .window = { .top_left = { 0, 0 }, .btm_right = { self->width - 1, self->height - 1 } },
            .stretch = { true, true, true, true },
            .flags.update_once_configured = 1,
        };
        check(esp_isp_blc_configure(self->isp, &blc_cfg), "black level");
        check(esp_isp_blc_enable(self->isp), "black level enable");
        esp_isp_blc_offset_t blc_off = { BLACK_LEVEL, BLACK_LEVEL, BLACK_LEVEL, BLACK_LEVEL };
        check(esp_isp_blc_set_correction_offset(self->isp, &blc_off), "black level offset");
        // A little more colour and contrast than the plain demosaic gives (1 + n/128).
        esp_isp_color_config_t color_cfg = {
            .color_contrast = { .integer = 1, .decimal = 16 },
            .color_saturation = { .integer = 1, .decimal = 48 },
            .flags.update_once_configured = 1,
        };
        check(esp_isp_color_configure(self->isp, &color_cfg), "colour");
        check(esp_isp_color_enable(self->isp), "colour enable");
        set_wb(self);
        isp_gamma_curve_points_t pts;
        check(esp_isp_gamma_fill_curve_points(gamma_curve, &pts), "gamma curve");
        for (color_component_t c = COLOR_COMPONENT_R; c <= COLOR_COMPONENT_B; c++) {
            check(esp_isp_gamma_configure(self->isp, c, &pts), "gamma");
        }
        check(esp_isp_gamma_enable(self->isp), "gamma enable");
        check(esp_isp_enable(self->isp), "ISP enable");

        ppa_client_config_t ppa_cfg = { .oper_type = PPA_OPERATION_SRM };
        check(ppa_register_client(&ppa_cfg, &self->ppa), "PPA");

        set_exposure(self);
        int on = 1;
        check(esp_cam_sensor_ioctl(self->sensor, ESP_CAM_SENSOR_IOC_S_STREAM, &on), "stream");
        check(esp_cam_ctlr_start(self->csi), "CSI start");
        nlr_pop();
    } else {
        camera_close(self);
        nlr_jump(nlr.ret_val);
    }
    return MP_OBJ_FROM_PTR(self);
}

static camera_obj_t *get_open(mp_obj_t o) {
    camera_obj_t *self = MP_OBJ_TO_PTR(o);
    if (!self->open) {
        mp_raise_msg(&mp_type_OSError, MP_ERROR_TEXT("camera: closed"));
    }
    return self;
}

// From the image just made: mean of R, G, B (0-255) on a grid of about 64x36 points.
static void image_means(const uint16_t *px, int w, int h, uint32_t *r, uint32_t *g, uint32_t *b) {
    uint32_t sr = 0, sg = 0, sb = 0, n = 0;
    int sx = w / 64 ? w / 64 : 1, sy = h / 36 ? h / 36 : 1;
    for (int y = sy / 2; y < h; y += sy) {
        const uint16_t *row = px + (size_t)y * w;
        for (int x = sx / 2; x < w; x += sx) {
            uint16_t p = row[x];
            sr += (p >> 11) << 3;
            sg += ((p >> 5) & 0x3F) << 2;
            sb += (p & 0x1F) << 3;
            n++;
        }
    }
    *r = sr / n;
    *g = sg / n;
    *b = sb / n;
}

static void auto_adjust(camera_obj_t *self, int w, int h) {
    uint32_t r, g, b;
    image_means((const uint16_t *)self->out, w, h, &r, &g, &b);
    if (self->ae) {
        uint32_t luma = (r + 2 * g + b) / 4;
        if (luma < 1) {
            luma = 1;
        }
        // A step towards the target: exposure first, then gain; a dead band stops the hunting.
        if (luma < AE_TARGET - 12 || luma > AE_TARGET + 12) {
            float ratio = (float)AE_TARGET / luma;
            ratio = ratio > 2.0f ? 2.0f : ratio < 0.5f ? 0.5f : ratio;
            ratio = sqrtf(ratio);  // halfway, in steps: the frame seen is a few frames old
            if (ratio > 1.0f) {
                uint32_t e = (uint32_t)(self->exp * ratio) + 1;
                if (e > self->exp_max) {
                    e = self->exp_max;
                    if (self->gain < self->gain_max) {
                        self->gain++;
                    }
                }
                self->exp = e;
            } else {
                if (self->gain > 0) {
                    self->gain--;
                } else {
                    uint32_t e = (uint32_t)(self->exp * ratio);
                    self->exp = e < self->exp_min ? self->exp_min : e;
                }
            }
            set_exposure(self);
        }
    }
    if (self->awb && r > 8 && b > 8 && g > 8) {
        // Gray world: the mean of the picture is gray. A quarter of the way each frame.
        uint32_t want_r = self->wb_r * g / r, want_b = self->wb_b * g / b;
        want_r = want_r > 1023 ? 1023 : want_r < 128 ? 128 : want_r;
        want_b = want_b > 1023 ? 1023 : want_b < 128 ? 128 : want_b;
        self->wb_r = (3 * self->wb_r + want_r) / 4;
        self->wb_b = (3 * self->wb_b + want_b) / 4;
        set_wb(self);
    }
}

// snapshot(width, height, mirror=False): the latest frame scaled to cover width x height
// (cropped at the centre to the same aspect), RGB565 little endian as LVGL wants; None before
// the first frame.
static mp_obj_t camera_snapshot(size_t n_args, const mp_obj_t *pos_args, mp_map_t *kw_args) {
    enum { ARG_self, ARG_width, ARG_height, ARG_mirror, ARG_swap };
    static const mp_arg_t allowed_args[] = {
        { MP_QSTR_self, MP_ARG_REQUIRED | MP_ARG_OBJ, {.u_obj = MP_OBJ_NULL} },
        { MP_QSTR_width, MP_ARG_REQUIRED | MP_ARG_INT, {.u_int = 0} },
        { MP_QSTR_height, MP_ARG_REQUIRED | MP_ARG_INT, {.u_int = 0} },
        { MP_QSTR_mirror, MP_ARG_KW_ONLY | MP_ARG_BOOL, {.u_bool = false} },
        { MP_QSTR_swap, MP_ARG_KW_ONLY | MP_ARG_BOOL, {.u_bool = false} },
    };
    mp_arg_val_t args[MP_ARRAY_SIZE(allowed_args)];
    mp_arg_parse_all(n_args, pos_args, kw_args, MP_ARRAY_SIZE(allowed_args), allowed_args, args);
    camera_obj_t *self = get_open(args[ARG_self].u_obj);
    int ow = args[ARG_width].u_int, oh = args[ARG_height].u_int;
    if (ow < 16 || oh < 16 || ow > 4096 || oh > 4096) {
        mp_raise_ValueError(MP_ERROR_TEXT("camera: size out of range"));
    }
    size_t need = ((size_t)ow * oh * 2 + 127) & ~(size_t)127;
    if (need > self->out_cap) {
        heap_caps_free(self->out);
        self->out = heap_caps_aligned_calloc(128, 1, need, MALLOC_CAP_SPIRAM);
        self->out_cap = self->out ? need : 0;
        if (self->out == NULL) {
            mp_raise_msg(&mp_type_MemoryError, MP_ERROR_TEXT("camera: no PSRAM for the picture"));
        }
    }
    portENTER_CRITICAL(&self->lock);
    int i = self->latest;
    self->reading = i;
    portEXIT_CRITICAL(&self->lock);
    if (i < 0) {
        return mp_const_none;
    }
    // The PPA scales in steps of 1/16: the smallest step that covers the picture, and the
    // centre of the frame that it needs.
    float s = fmaxf((float)ow / self->width, (float)oh / self->height);
    s = ceilf(s * 16.0f) / 16.0f;
    uint32_t bw = (uint32_t)(ow / s), bh = (uint32_t)(oh / s);
    bw = bw > self->width ? self->width : bw;
    bh = bh > self->height ? self->height : bh;
    ppa_srm_oper_config_t op = {
        .in = {
            .buffer = self->fb[i],
            .pic_w = self->width,
            .pic_h = self->height,
            .block_w = bw,
            .block_h = bh,
            .block_offset_x = (self->width - bw) / 2,
            .block_offset_y = (self->height - bh) / 2,
            .srm_cm = PPA_SRM_COLOR_MODE_RGB565,
        },
        .out = {
            .buffer = self->out,
            .buffer_size = self->out_cap,
            .pic_w = ow,
            .pic_h = oh,
            .srm_cm = PPA_SRM_COLOR_MODE_RGB565,
        },
        .rotation_angle = PPA_SRM_ROTATION_ANGLE_0,
        .scale_x = s,
        .scale_y = s,
        .mirror_x = args[ARG_mirror].u_bool,
        .byte_swap = args[ARG_swap].u_bool,
        .mode = PPA_TRANS_MODE_BLOCKING,
    };
    esp_err_t err;
    MP_THREAD_GIL_EXIT();
    err = ppa_do_scale_rotate_mirror(self->ppa, &op);
    MP_THREAD_GIL_ENTER();
    portENTER_CRITICAL(&self->lock);
    self->reading = -1;
    portEXIT_CRITICAL(&self->lock);
    check(err, "PPA");
    if (self->ae || self->awb) {
        auto_adjust(self, ow, oh);
    }
    return mp_obj_new_memoryview('B', (size_t)ow * oh * 2, self->out);
}
static MP_DEFINE_CONST_FUN_OBJ_KW(camera_snapshot_obj, 3, camera_snapshot);

// exposure() -> lines; exposure(lines) sets it and turns the auto exposure off.
static mp_obj_t camera_exposure(size_t n_args, const mp_obj_t *args) {
    camera_obj_t *self = get_open(args[0]);
    if (n_args == 1) {
        return mp_obj_new_int_from_uint(self->exp);
    }
    mp_int_t e = mp_obj_get_int(args[1]);
    self->exp = e < (mp_int_t)self->exp_min ? self->exp_min : e > (mp_int_t)self->exp_max ? self->exp_max : (uint32_t)e;
    self->ae = false;
    check(set_exposure(self), "exposure");
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_VAR_BETWEEN(camera_exposure_obj, 1, 2, camera_exposure);

// gain() -> index; gain(index) sets it and turns the auto exposure off.
static mp_obj_t camera_gain(size_t n_args, const mp_obj_t *args) {
    camera_obj_t *self = get_open(args[0]);
    if (n_args == 1) {
        return mp_obj_new_int_from_uint(self->gain);
    }
    mp_int_t g = mp_obj_get_int(args[1]);
    self->gain = g < 0 ? 0 : g > (mp_int_t)self->gain_max ? self->gain_max : (uint32_t)g;
    self->ae = false;
    check(set_exposure(self), "gain");
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_VAR_BETWEEN(camera_gain_obj, 1, 2, camera_gain);

// auto(on): auto exposure and white balance together; auto() tells whether they are on.
static mp_obj_t camera_auto(size_t n_args, const mp_obj_t *args) {
    camera_obj_t *self = get_open(args[0]);
    if (n_args == 1) {
        return mp_obj_new_bool(self->ae && self->awb);
    }
    self->ae = self->awb = mp_obj_is_true(args[1]);
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_VAR_BETWEEN(camera_auto_obj, 1, 2, camera_auto);

// info(): a dict with the sensor's size, the limits and the white balance gains, for tests.
static mp_obj_t camera_info(mp_obj_t self_in) {
    camera_obj_t *self = get_open(self_in);
    mp_obj_t d = mp_obj_new_dict(8);
    mp_obj_dict_store(d, MP_OBJ_NEW_QSTR(MP_QSTR_width), MP_OBJ_NEW_SMALL_INT(self->width));
    mp_obj_dict_store(d, MP_OBJ_NEW_QSTR(MP_QSTR_height), MP_OBJ_NEW_SMALL_INT(self->height));
    mp_obj_dict_store(d, MP_OBJ_NEW_QSTR(MP_QSTR_exposure), mp_obj_new_tuple(3, (mp_obj_t[]) {
        mp_obj_new_int(self->exp), mp_obj_new_int(self->exp_min), mp_obj_new_int(self->exp_max)
    }));
    mp_obj_dict_store(d, MP_OBJ_NEW_QSTR(MP_QSTR_gain), mp_obj_new_tuple(2, (mp_obj_t[]) {
        mp_obj_new_int(self->gain), mp_obj_new_int(self->gain_max)
    }));
    mp_obj_dict_store(d, MP_OBJ_NEW_QSTR(MP_QSTR_wb), mp_obj_new_tuple(2, (mp_obj_t[]) {
        mp_obj_new_int(self->wb_r), mp_obj_new_int(self->wb_b)
    }));
    return d;
}
static MP_DEFINE_CONST_FUN_OBJ_1(camera_info_obj, camera_info);

static mp_obj_t camera_close_m(mp_obj_t self_in) {
    camera_close(MP_OBJ_TO_PTR(self_in));
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_1(camera_close_obj, camera_close_m);

static void camera_attr(mp_obj_t self_in, qstr attr, mp_obj_t *dest) {
    camera_obj_t *self = MP_OBJ_TO_PTR(self_in);
    if (dest[0] == MP_OBJ_NULL && attr == MP_QSTR_frames) {
        dest[0] = mp_obj_new_int_from_uint(self->frames);
    } else {
        dest[1] = MP_OBJ_SENTINEL;  // look in the locals dict
    }
}

static const mp_rom_map_elem_t camera_locals_dict_table[] = {
    { MP_ROM_QSTR(MP_QSTR_snapshot), MP_ROM_PTR(&camera_snapshot_obj) },
    { MP_ROM_QSTR(MP_QSTR_exposure), MP_ROM_PTR(&camera_exposure_obj) },
    { MP_ROM_QSTR(MP_QSTR_gain), MP_ROM_PTR(&camera_gain_obj) },
    { MP_ROM_QSTR(MP_QSTR_auto), MP_ROM_PTR(&camera_auto_obj) },
    { MP_ROM_QSTR(MP_QSTR_info), MP_ROM_PTR(&camera_info_obj) },
    { MP_ROM_QSTR(MP_QSTR_close), MP_ROM_PTR(&camera_close_obj) },
    { MP_ROM_QSTR(MP_QSTR_deinit), MP_ROM_PTR(&camera_close_obj) },
    { MP_ROM_QSTR(MP_QSTR___del__), MP_ROM_PTR(&camera_close_obj) },
};
static MP_DEFINE_CONST_DICT(camera_locals_dict, camera_locals_dict_table);

MP_DEFINE_CONST_OBJ_TYPE(
    camera_type,
    MP_QSTR_Camera,
    MP_TYPE_FLAG_NONE,
    make_new, camera_make_new,
    attr, camera_attr,
    locals_dict, &camera_locals_dict
    );

static const mp_rom_map_elem_t camera_module_globals_table[] = {
    { MP_ROM_QSTR(MP_QSTR___name__), MP_ROM_QSTR(MP_QSTR_camera) },
    { MP_ROM_QSTR(MP_QSTR_Camera), MP_ROM_PTR(&camera_type) },
};
static MP_DEFINE_CONST_DICT(camera_module_globals, camera_module_globals_table);

const mp_obj_module_t camera_module = {
    .base = { &mp_type_module },
    .globals = (mp_obj_dict_t *)&camera_module_globals,
};

MP_REGISTER_MODULE(MP_QSTR_camera, camera_module);
