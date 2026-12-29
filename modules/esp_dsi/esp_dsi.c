// esp_dsi: MIPI-DSI panel on the ESP32-P4, through ESP-IDF's esp_lcd (DSI bus, DBI command
// channel, DPI video). Same interface as esp_rgb (ESP32-S3), st_ltdc (STM32) and rgbpanel
// (RP2350):
//
//   import esp_dsi, panels
//   esp_dsi.init(**panels.get("JD9165_JC1060P470"))
//   fb = esp_dsi.framebuffer(1)      # memoryview 'H', width * height
//   esp_dsi.swap()                   # shown at the next frame
//
// Pins and the panel controller are data in the board's mpconfigboard.h (MICROPY_HW_DSI_*);
// the controller's initialisation is in jd9165_init.h. The framebuffers are in PSRAM,
// allocated by esp_lcd outside the GC heap: they stay valid across a soft reset, so the
// image stays too. The DPI reads them by DMA; what the CPU writes is in its cache until it
// is written back, which esp_lcd_panel_draw_bitmap() does for a framebuffer of its own: every
// change of buffer and every flush goes through it. After deinit(), or an init() with other
// settings, the framebuffers are freed: a memoryview that framebuffer() gave is no longer valid.
//
// LVGL (when the firmware has the binding): lv_display_create() renders in DIRECT mode into
// the framebuffers, lv_tick_install() gives LVGL the millisecond tick. This port has no board
// hook at the end of a soft reset, where the other drivers forget LVGL's state: the board's
// _boot.py calls lvgl_guard(), as with esp_rgb (and as lv.init() does since omnipython-lvgl 9.6.4).

#include <string.h>

#include "py/mphal.h"
#include "py/obj.h"
#include "py/objarray.h"
#include "py/runtime.h"

#include "driver/gpio.h"
#include "esp_err.h"
#include "esp_lcd_mipi_dsi.h"
#include "esp_lcd_panel_io.h"
#include "esp_lcd_panel_ops.h"
#include "esp_ldo_regulator.h"
#include "esp_rom_gpio.h"
#include "esp_rom_sys.h"
#include "soc/gpio_sig_map.h"

#include "jd9165_init.h"

#if __has_include("lvgl/lvgl.h")
#define ESP_DSI_LVGL (1)
#include "lvgl/lvgl.h"
// From the LVGL binding: forgets LVGL's GC-allocated global state.
void mp_lv_deinit_gc(void);
#else
#define ESP_DSI_LVGL (0)
#endif

// Accepted for the interface of esp_rgb and st_ltdc; the DSI host sets its own polarities.
#define POL_HS (1)
#define POL_VS (2)
#define POL_DE (4)
#define POL_PC (8)

#ifndef MICROPY_HW_DSI_RST
#define MICROPY_HW_DSI_RST (-1)
#endif

// init()'s arguments that make the panel's mode: all of them but the backlight, which comes last.
#define MODE_N 14

static struct {
    esp_ldo_channel_handle_t phy_ldo;
    esp_lcd_dsi_bus_handle_t bus;
    esp_lcd_panel_io_handle_t io;
    esp_lcd_panel_handle_t panel;
    int width, height, buffers, shown, backlight;
    uint32_t pclk_hz, lane_mbps, htotal, vtotal;
    int mode[MODE_N];        // init()'s arguments of the running panel
    uint8_t panel_id[3];
    void *fb[2];
    volatile uint32_t frames;
    uint32_t flush_errors;
} st;

static bool IRAM_ATTR on_frame(esp_lcd_panel_handle_t panel, esp_lcd_dpi_panel_event_data_t *edata, void *arg) {
    st.frames++;
    return false;
}

static void check(esp_err_t err) {
    if (err != ESP_OK) {
        mp_raise_msg_varg(&mp_type_OSError, MP_ERROR_TEXT("esp_lcd: %s"), esp_err_to_name(err));
    }
}

static void set_backlight(int percent) {
    st.backlight = percent;
    // Take the pin back as a plain output: a PWM on it (display_driver's) leaves it routed to
    // the LEDC, also once a soft reset has stopped the PWM, and then the level written here
    // never reaches the pin: the panel runs with its backlight off.
    esp_rom_gpio_connect_out_signal(MICROPY_HW_DSI_BL, SIG_GPIO_OUT_IDX, false, false);
    gpio_set_direction(MICROPY_HW_DSI_BL, GPIO_MODE_OUTPUT);
    gpio_set_level(MICROPY_HW_DSI_BL, percent > 0);
}

static void panel_stop(void) {
    if (st.panel != NULL) {
        esp_lcd_panel_del(st.panel);
        st.panel = NULL;
    }
    if (st.io != NULL) {
        esp_lcd_panel_io_del(st.io);
        st.io = NULL;
    }
    if (st.bus != NULL) {
        esp_lcd_del_dsi_bus(st.bus);
        st.bus = NULL;
    }
    // Nothing of that panel stays: init() must not take its settings for those of a running
    // one, and its framebuffers are freed.
    st.width = st.height = st.buffers = st.shown = 0;
    st.pclk_hz = st.lane_mbps = st.htotal = st.vtotal = 0;
    memset(st.mode, 0, sizeof(st.mode));
    st.fb[0] = st.fb[1] = NULL;
}

#if ESP_DSI_LVGL
// True while LVGL has a display that draws in the framebuffers of this module. A soft reset
// forgets LVGL (lvgl_guard), and its displays with it.
static bool lvgl_display_exists(void) {
    if (!lv_is_initialized()) {
        return false;
    }
    for (lv_display_t *d = lv_display_get_next(NULL); d != NULL; d = lv_display_get_next(d)) {
        if (lv_display_get_driver_data(d) == &st) {
            return true;
        }
    }
    return false;
}
#endif

// Before the framebuffers are freed: LVGL would go on drawing where they were.
static void check_not_in_use(void) {
    #if ESP_DSI_LVGL
    if (lvgl_display_exists()) {
        mp_raise_msg(&mp_type_RuntimeError,
            MP_ERROR_TEXT("LVGL draws in the framebuffers: delete its display or soft reset first"));
    }
    #endif
}

// The panel's controller, through the DBI channel, before the video starts.
static esp_err_t controller_init(void) {
    if (MICROPY_HW_DSI_RST >= 0) {
        gpio_reset_pin(MICROPY_HW_DSI_RST);
        gpio_set_direction(MICROPY_HW_DSI_RST, GPIO_MODE_OUTPUT);
        gpio_set_level(MICROPY_HW_DSI_RST, 0);
        mp_hal_delay_ms(10);
        gpio_set_level(MICROPY_HW_DSI_RST, 1);
        mp_hal_delay_ms(120);
    } else {
        esp_err_t err = esp_lcd_panel_io_tx_param(st.io, 0x01, NULL, 0);  // software reset
        if (err != ESP_OK) {
            return err;
        }
        mp_hal_delay_ms(120);
    }
    // The ID, for info(): a panel that answers is a DSI link that works.
    memset(st.panel_id, 0, sizeof(st.panel_id));
    esp_lcd_panel_io_rx_param(st.io, 0x04, st.panel_id, 3);
    for (size_t i = 0; i < MP_ARRAY_SIZE(jd9165_init); i++) {
        const jd9165_cmd_t *c = &jd9165_init[i];
        esp_err_t err = esp_lcd_panel_io_tx_param(st.io, c->cmd, c->data, c->len);
        if (err != ESP_OK) {
            return err;
        }
        if (c->delay_ms) {
            mp_hal_delay_ms(c->delay_ms);
        }
    }
    return ESP_OK;
}

static mp_obj_t esp_dsi_init(size_t n_args, const mp_obj_t *pos_args, mp_map_t *kw_args) {
    enum { ARG_width, ARG_height, ARG_hsync, ARG_hbp, ARG_hfp, ARG_vsync, ARG_vbp, ARG_vfp,
           ARG_polarity, ARG_pclk_hz, ARG_lanes, ARG_lane_mbps, ARG_clk_src, ARG_buffers, ARG_backlight };
    static const mp_arg_t allowed[] = {
        { MP_QSTR_width, MP_ARG_REQUIRED | MP_ARG_INT, {.u_int = 0} },
        { MP_QSTR_height, MP_ARG_REQUIRED | MP_ARG_INT, {.u_int = 0} },
        { MP_QSTR_hsync, MP_ARG_REQUIRED | MP_ARG_INT, {.u_int = 0} },
        { MP_QSTR_hbp, MP_ARG_REQUIRED | MP_ARG_INT, {.u_int = 0} },
        { MP_QSTR_hfp, MP_ARG_REQUIRED | MP_ARG_INT, {.u_int = 0} },
        { MP_QSTR_vsync, MP_ARG_REQUIRED | MP_ARG_INT, {.u_int = 0} },
        { MP_QSTR_vbp, MP_ARG_REQUIRED | MP_ARG_INT, {.u_int = 0} },
        { MP_QSTR_vfp, MP_ARG_REQUIRED | MP_ARG_INT, {.u_int = 0} },
        { MP_QSTR_polarity, MP_ARG_KW_ONLY | MP_ARG_INT, {.u_int = 0} },
        // ESP-IDF 5.5.2 divides its 240 MHz by a whole number, rounding down, and truncates the
        // line timings it converts to lane clocks (5.5.5 rounds and compensates): a pixel clock
        // reached exactly and a whole number of lane clocks per pixel give the same timing on
        // both and keep the image still (panels.py).
        { MP_QSTR_pclk_hz, MP_ARG_KW_ONLY | MP_ARG_INT, {.u_int = 48000000} },
        { MP_QSTR_lanes, MP_ARG_KW_ONLY | MP_ARG_INT, {.u_int = 2} },
        { MP_QSTR_lane_mbps, MP_ARG_KW_ONLY | MP_ARG_INT, {.u_int = 768} },
        { MP_QSTR_clk_src, MP_ARG_KW_ONLY | MP_ARG_INT, {.u_int = 0} },
        { MP_QSTR_buffers, MP_ARG_KW_ONLY | MP_ARG_INT, {.u_int = 2} },
        { MP_QSTR_backlight, MP_ARG_KW_ONLY | MP_ARG_INT, {.u_int = 100} },
    };
    mp_arg_val_t a[MP_ARRAY_SIZE(allowed)];
    mp_arg_parse_all(n_args, pos_args, kw_args, MP_ARRAY_SIZE(allowed), allowed, a);

    int buffers = a[ARG_buffers].u_int, width = a[ARG_width].u_int, height = a[ARG_height].u_int;
    uint32_t pclk_hz = a[ARG_pclk_hz].u_int;
    if (buffers < 1 || buffers > 2) {
        mp_raise_ValueError(MP_ERROR_TEXT("buffers must be 1 or 2"));
    }
    if (pclk_hz % 1000000 != 0) {
        mp_raise_ValueError(MP_ERROR_TEXT("pclk_hz must be whole MHz"));
    }
    MP_STATIC_ASSERT(ARG_backlight == MODE_N);
    int mode[MODE_N];
    for (int i = 0; i < MODE_N; i++) {
        mode[i] = a[i].u_int;
    }
    // Already running with these settings: the image stays, as after a soft reset.
    if (st.panel != NULL) {
        if (memcmp(st.mode, mode, sizeof(mode)) == 0) {
            set_backlight(a[ARG_backlight].u_int);
            return mp_const_none;
        }
        check_not_in_use();
        panel_stop();
    }

    gpio_reset_pin(MICROPY_HW_DSI_BL);
    gpio_set_direction(MICROPY_HW_DSI_BL, GPIO_MODE_OUTPUT);
    gpio_set_level(MICROPY_HW_DSI_BL, 0);

    // The D-PHY's 2.5 V, from one of the chip's LDOs. Taken once, kept for good.
    if (st.phy_ldo == NULL) {
        esp_ldo_channel_config_t ldo = {
            .chan_id = MICROPY_HW_DSI_PHY_LDO_CHAN,
            .voltage_mv = MICROPY_HW_DSI_PHY_LDO_MV,
        };
        check(esp_ldo_acquire_channel(&ldo, &st.phy_ldo));
    }

    esp_lcd_dsi_bus_config_t bus_cfg = {
        .bus_id = 0,
        .num_data_lanes = a[ARG_lanes].u_int,
        // 0: esp_lcd picks the PHY's reference clock by chip revision. MIPI_DSI_PHY_CLK_SRC_DEFAULT
        // is the one of revisions before 3, and on revision 3 esp_lcd_new_dsi_bus() aborts with it.
        .phy_clk_src = 0,
        .lane_bit_rate_mbps = a[ARG_lane_mbps].u_int,
    };
    check(esp_lcd_new_dsi_bus(&bus_cfg, &st.bus));
    esp_lcd_dbi_io_config_t io_cfg = { .virtual_channel = 0, .lcd_cmd_bits = 8, .lcd_param_bits = 8 };
    esp_err_t err = esp_lcd_new_panel_io_dbi(st.bus, &io_cfg, &st.io);

    esp_lcd_dpi_panel_config_t dpi_cfg = {
        .virtual_channel = 0,
        // The pixel clock is the source divided by a whole number, rounded down: PLL_F240M (0, the
        // default) or PLL_F160M (1).
        .dpi_clk_src = a[ARG_clk_src].u_int == 1 ? MIPI_DSI_DPI_CLK_SRC_PLL_F160M : MIPI_DSI_DPI_CLK_SRC_DEFAULT,
        .dpi_clock_freq_mhz = pclk_hz / 1000000,
        .in_color_format = LCD_COLOR_FMT_RGB565,
        .num_fbs = buffers,
        .video_timing = {
            .h_size = width,
            .v_size = height,
            .hsync_pulse_width = a[ARG_hsync].u_int,
            .hsync_back_porch = a[ARG_hbp].u_int,
            .hsync_front_porch = a[ARG_hfp].u_int,
            .vsync_pulse_width = a[ARG_vsync].u_int,
            .vsync_back_porch = a[ARG_vbp].u_int,
            .vsync_front_porch = a[ARG_vfp].u_int,
        },
    };
    if (err == ESP_OK) {
        err = esp_lcd_new_panel_dpi(st.bus, &dpi_cfg, &st.panel);
    }
    if (err == ESP_OK) {
        esp_lcd_dpi_panel_event_callbacks_t cbs = { .on_refresh_done = on_frame };
        err = esp_lcd_dpi_panel_register_event_callbacks(st.panel, &cbs, NULL);
    }
    if (err == ESP_OK) {
        // Its waits let a KeyboardInterrupt through: the panel made above, not started, would
        // stay with the settings of the one before, and the next init() with those settings
        // would take it for running.
        nlr_buf_t nlr;
        if (nlr_push(&nlr) == 0) {
            err = controller_init();
            nlr_pop();
        } else {
            panel_stop();
            nlr_jump(nlr.ret_val);
        }
    }
    if (err == ESP_OK) {
        err = esp_lcd_panel_init(st.panel);  // starts the video
    }
    if (err == ESP_OK) {
        err = buffers == 2
            ? esp_lcd_dpi_panel_get_frame_buffer(st.panel, 2, &st.fb[0], &st.fb[1])
            : esp_lcd_dpi_panel_get_frame_buffer(st.panel, 1, &st.fb[0]);
    }
    if (err != ESP_OK) {
        panel_stop();
        check(err);
    }
    if (buffers == 1) {
        st.fb[1] = NULL;
    }
    memcpy(st.mode, mode, sizeof(mode));
    st.width = width;
    st.height = height;
    st.buffers = buffers;
    st.shown = 0;
    st.flush_errors = 0;
    st.pclk_hz = pclk_hz;
    st.lane_mbps = bus_cfg.lane_bit_rate_mbps;
    st.htotal = width + dpi_cfg.video_timing.hsync_pulse_width + dpi_cfg.video_timing.hsync_back_porch
        + dpi_cfg.video_timing.hsync_front_porch;
    st.vtotal = height + dpi_cfg.video_timing.vsync_pulse_width + dpi_cfg.video_timing.vsync_back_porch
        + dpi_cfg.video_timing.vsync_front_porch;
    set_backlight(a[ARG_backlight].u_int);
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_KW(esp_dsi_init_obj, 0, esp_dsi_init);

static void check_running(void) {
    if (st.panel == NULL) {
        mp_raise_msg(&mp_type_RuntimeError, MP_ERROR_TEXT("panel not started"));
    }
}

static mp_obj_t esp_dsi_deinit(void) {
    check_not_in_use();
    panel_stop();
    set_backlight(0);
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_0(esp_dsi_deinit_obj, esp_dsi_deinit);

static mp_obj_t esp_dsi_framebuffer(size_t n_args, const mp_obj_t *args) {
    check_running();
    mp_int_t i = n_args > 0 ? mp_obj_get_int(args[0]) : 0;
    if (i < 0 || i >= st.buffers) {
        mp_raise_ValueError(MP_ERROR_TEXT("no such framebuffer"));
    }
    return mp_obj_new_memoryview('H' | MP_OBJ_ARRAY_TYPECODE_FLAG_RW, st.width * st.height, st.fb[i]);
}
static MP_DEFINE_CONST_FUN_OBJ_VAR_BETWEEN(esp_dsi_framebuffer_obj, 0, 1, esp_dsi_framebuffer);

static mp_obj_t esp_dsi_shown(void) {
    return MP_OBJ_NEW_SMALL_INT(st.shown);
}
static MP_DEFINE_CONST_FUN_OBJ_0(esp_dsi_shown_obj, esp_dsi_shown);

// Wait for the next frame. False on a timeout.
static bool wait_frame(int timeout_ms) {
    uint32_t f = st.frames, t0 = mp_hal_ticks_ms();
    while (st.frames == f) {
        if ((int)(mp_hal_ticks_ms() - t0) >= timeout_ms) {
            return false;
        }
        mp_hal_delay_ms(1);
    }
    return true;
}

static mp_obj_t esp_dsi_wait_vsync(size_t n_args, const mp_obj_t *args) {
    check_running();
    return mp_obj_new_bool(wait_frame(n_args > 0 ? mp_obj_get_int(args[0]) : 100));
}
static MP_DEFINE_CONST_FUN_OBJ_VAR_BETWEEN(esp_dsi_wait_vsync_obj, 0, 1, esp_dsi_wait_vsync);

// Rows y0..y1 (excluded) of framebuffer i, written back from the cache; with i not the one
// shown, it is shown from the next frame. esp_lcd recognises its own framebuffer and only
// does that, it copies nothing.
static esp_err_t show_rows_err(int i, int y0, int y1) {
    esp_err_t err = esp_lcd_panel_draw_bitmap(st.panel, 0, y0, st.width, y1, st.fb[i]);
    if (err == ESP_OK) {
        st.shown = i;
    }
    return err;
}

static void show_rows(int i, int y0, int y1) {
    check(show_rows_err(i, y0, y1));
}

static void show_buffer(int i) {
    show_rows(i, 0, st.height);
}

static mp_obj_t esp_dsi_swap(size_t n_args, const mp_obj_t *args) {
    check_running();
    if (st.buffers != 2) {
        mp_raise_msg(&mp_type_RuntimeError, MP_ERROR_TEXT("one framebuffer only"));
    }
    show_buffer(1 - st.shown);
    return mp_obj_new_bool(wait_frame(n_args > 0 ? mp_obj_get_int(args[0]) : 100));
}
static MP_DEFINE_CONST_FUN_OBJ_VAR_BETWEEN(esp_dsi_swap_obj, 0, 1, esp_dsi_swap);

// What the CPU wrote into the framebuffer shown reaches the panel: with one framebuffer, after
// drawing in it from Python.
static mp_obj_t esp_dsi_flush(void) {
    check_running();
    show_buffer(st.shown);
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_0(esp_dsi_flush_obj, esp_dsi_flush);

// The DSI host's own test pattern instead of the framebuffers: 0 off, 1 horizontal bars,
// 2 vertical bars, 3 bit-error pattern. It reads no memory: a clean pattern with a broken image
// points at the framebuffers, a broken pattern at the link.
static mp_obj_t esp_dsi_pattern(mp_obj_t kind) {
    check_running();
    static const mipi_dsi_pattern_type_t kinds[] = {
        MIPI_DSI_PATTERN_NONE, MIPI_DSI_PATTERN_BAR_HORIZONTAL, MIPI_DSI_PATTERN_BAR_VERTICAL,
        MIPI_DSI_PATTERN_BER_VERTICAL,
    };
    mp_int_t k = mp_obj_get_int(kind);
    if (k < 0 || k >= (mp_int_t)MP_ARRAY_SIZE(kinds)) {
        mp_raise_ValueError(MP_ERROR_TEXT("pattern 0-3"));
    }
    check(esp_lcd_dpi_panel_set_pattern(st.panel, kinds[k]));
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_1(esp_dsi_pattern_obj, esp_dsi_pattern);

static mp_obj_t esp_dsi_backlight(size_t n_args, const mp_obj_t *args) {
    if (n_args > 0) {
        set_backlight(mp_obj_get_int(args[0]));
    }
    return MP_OBJ_NEW_SMALL_INT(st.backlight);
}
static MP_DEFINE_CONST_FUN_OBJ_VAR_BETWEEN(esp_dsi_backlight_obj, 0, 1, esp_dsi_backlight);

static mp_obj_t esp_dsi_frame_count(void) {
    return mp_obj_new_int_from_uint(st.frames);
}
static MP_DEFINE_CONST_FUN_OBJ_0(esp_dsi_frame_count_obj, esp_dsi_frame_count);

static void dict_store(mp_obj_t d, qstr k, mp_obj_t v) {
    mp_obj_dict_store(d, MP_OBJ_NEW_QSTR(k), v);
}

static mp_obj_t esp_dsi_info(void) {
    mp_obj_t d = mp_obj_new_dict(0);
    dict_store(d, MP_QSTR_running, mp_obj_new_bool(st.panel != NULL));
    dict_store(d, MP_QSTR_width, MP_OBJ_NEW_SMALL_INT(st.width));
    dict_store(d, MP_QSTR_height, MP_OBJ_NEW_SMALL_INT(st.height));
    dict_store(d, MP_QSTR_buffers, MP_OBJ_NEW_SMALL_INT(st.buffers));
    dict_store(d, MP_QSTR_shown, MP_OBJ_NEW_SMALL_INT(st.shown));
    dict_store(d, MP_QSTR_frames, mp_obj_new_int_from_uint(st.frames));
    dict_store(d, MP_QSTR_flush_errors, mp_obj_new_int_from_uint(st.flush_errors));
    dict_store(d, MP_QSTR_pclk, mp_obj_new_int_from_uint(st.pclk_hz));
    dict_store(d, MP_QSTR_lane_mbps, mp_obj_new_int_from_uint(st.lane_mbps));
    dict_store(d, MP_QSTR_backlight, MP_OBJ_NEW_SMALL_INT(st.backlight));
    dict_store(d, MP_QSTR_fb_addr, mp_obj_new_int_from_uint((uint32_t)st.fb[0]));
    dict_store(d, MP_QSTR_panel_id, mp_obj_new_bytes(st.panel_id, sizeof(st.panel_id)));
    if (st.htotal != 0) {
        dict_store(d, MP_QSTR_fps_nominal, mp_obj_new_float((mp_float_t)st.pclk_hz / (st.htotal * st.vtotal)));
    }
    return d;
}
static MP_DEFINE_CONST_FUN_OBJ_0(esp_dsi_info_obj, esp_dsi_info);

#if ESP_DSI_LVGL

static uint32_t lv_tick_ms(void) {
    return mp_hal_ticks_ms();
}

static mp_obj_t esp_dsi_lv_tick_install(void) {
    lv_tick_set_cb(lv_tick_ms);
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_0(esp_dsi_lv_tick_install_obj, esp_dsi_lv_tick_install);

static uint32_t flush_frame;

// Two buffers: the new one is asked for here, written back and taken by the panel at the next
// frame. LVGL waits for that only when it next needs the other buffer, in lv_flush_wait_cb.
// One buffer: the rows LVGL redrew are written back.
// No exception from here: it would leave LVGL in the middle of a refresh. An error is counted,
// for info().
static void lv_flush_cb(lv_display_t *disp, const lv_area_t *area, uint8_t *px_map) {
    esp_err_t err = ESP_OK;
    if (st.buffers == 2) {
        if (lv_display_flush_is_last(disp)) {
            err = show_rows_err(px_map == st.fb[1], 0, st.height);
            // The frames are counted from here, after the call: it writes 1.2 MB back from the
            // cache and only then changes buffer, so a frame that ends meanwhile starts again
            // on the old one. Counted from before the call, that frame end let
            // lv_flush_wait_cb go, and LVGL drew in the buffer still on the panel.
            flush_frame = st.frames;
            if (err == ESP_OK) {
                return;
            }
        }
    } else {
        err = show_rows_err(0, area->y1, area->y2 + 1);
    }
    if (err != ESP_OK) {
        st.flush_errors++;
    }
    lv_display_flush_ready(disp);
}

static void lv_flush_wait_cb(lv_display_t *disp) {
    uint32_t t0 = mp_hal_ticks_ms();
    while (st.buffers == 2 && st.frames == flush_frame && mp_hal_ticks_ms() - t0 < 100) {
        esp_rom_delay_us(100);
    }
    lv_display_flush_ready(disp);
}

// Its only job is its finaliser: see the top of this file.
static mp_obj_t lvgl_guard_del(mp_obj_t self) {
    mp_lv_deinit_gc();
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_1(lvgl_guard_del_obj, lvgl_guard_del);

static const mp_rom_map_elem_t lvgl_guard_locals_table[] = {
    { MP_ROM_QSTR(MP_QSTR___del__), MP_ROM_PTR(&lvgl_guard_del_obj) },
};
static MP_DEFINE_CONST_DICT(lvgl_guard_locals, lvgl_guard_locals_table);

static MP_DEFINE_CONST_OBJ_TYPE(lvgl_guard_type, MP_QSTR_lvgl_guard, MP_TYPE_FLAG_NONE,
    locals_dict, &lvgl_guard_locals);

static mp_obj_t esp_dsi_lv_display_create(void) {
    check_running();
    lv_display_t *disp = lv_display_create(st.width, st.height);
    lv_display_set_color_format(disp, LV_COLOR_FORMAT_RGB565);
    size_t bytes = st.width * st.height * 2;
    if (st.buffers == 2) {
        lv_display_set_buffers(disp, st.fb[1 - st.shown], st.fb[st.shown], bytes, LV_DISPLAY_RENDER_MODE_DIRECT);
    } else {
        lv_display_set_buffers(disp, st.fb[0], NULL, bytes, LV_DISPLAY_RENDER_MODE_DIRECT);
    }
    lv_display_set_flush_cb(disp, lv_flush_cb);
    lv_display_set_flush_wait_cb(disp, lv_flush_wait_cb);
    lv_display_set_driver_data(disp, &st);  // how lvgl_display_exists() knows it
    lv_display_set_default(disp);
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_0(esp_dsi_lv_display_create_obj, esp_dsi_lv_display_create);

static mp_obj_t esp_dsi_lvgl_guard_create(void) {
    MP_STATE_VM(esp_dsi_lvgl_guard) = mp_obj_malloc_with_finaliser(mp_obj_base_t, &lvgl_guard_type);
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_0(esp_dsi_lvgl_guard_obj, esp_dsi_lvgl_guard_create);

MP_REGISTER_ROOT_POINTER(mp_obj_t esp_dsi_lvgl_guard);

#endif // ESP_DSI_LVGL

static const mp_rom_map_elem_t esp_dsi_globals_table[] = {
    { MP_ROM_QSTR(MP_QSTR___name__), MP_ROM_QSTR(MP_QSTR_esp_dsi) },
    { MP_ROM_QSTR(MP_QSTR_init), MP_ROM_PTR(&esp_dsi_init_obj) },
    { MP_ROM_QSTR(MP_QSTR_deinit), MP_ROM_PTR(&esp_dsi_deinit_obj) },
    { MP_ROM_QSTR(MP_QSTR_framebuffer), MP_ROM_PTR(&esp_dsi_framebuffer_obj) },
    { MP_ROM_QSTR(MP_QSTR_shown), MP_ROM_PTR(&esp_dsi_shown_obj) },
    { MP_ROM_QSTR(MP_QSTR_swap), MP_ROM_PTR(&esp_dsi_swap_obj) },
    { MP_ROM_QSTR(MP_QSTR_flush), MP_ROM_PTR(&esp_dsi_flush_obj) },
    { MP_ROM_QSTR(MP_QSTR_wait_vsync), MP_ROM_PTR(&esp_dsi_wait_vsync_obj) },
    { MP_ROM_QSTR(MP_QSTR_backlight), MP_ROM_PTR(&esp_dsi_backlight_obj) },
    { MP_ROM_QSTR(MP_QSTR_pattern), MP_ROM_PTR(&esp_dsi_pattern_obj) },
    { MP_ROM_QSTR(MP_QSTR_frame_count), MP_ROM_PTR(&esp_dsi_frame_count_obj) },
    { MP_ROM_QSTR(MP_QSTR_info), MP_ROM_PTR(&esp_dsi_info_obj) },
    #if ESP_DSI_LVGL
    { MP_ROM_QSTR(MP_QSTR_lv_tick_install), MP_ROM_PTR(&esp_dsi_lv_tick_install_obj) },
    { MP_ROM_QSTR(MP_QSTR_lv_display_create), MP_ROM_PTR(&esp_dsi_lv_display_create_obj) },
    { MP_ROM_QSTR(MP_QSTR_lvgl_guard), MP_ROM_PTR(&esp_dsi_lvgl_guard_obj) },
    #endif
    { MP_ROM_QSTR(MP_QSTR_POL_HS), MP_ROM_INT(POL_HS) },
    { MP_ROM_QSTR(MP_QSTR_POL_VS), MP_ROM_INT(POL_VS) },
    { MP_ROM_QSTR(MP_QSTR_POL_DE), MP_ROM_INT(POL_DE) },
    { MP_ROM_QSTR(MP_QSTR_POL_PC), MP_ROM_INT(POL_PC) },
};
static MP_DEFINE_CONST_DICT(esp_dsi_globals, esp_dsi_globals_table);

const mp_obj_module_t esp_dsi_module = {
    .base = { &mp_type_module },
    .globals = (mp_obj_dict_t *)&esp_dsi_globals,
};
MP_REGISTER_MODULE(MP_QSTR_esp_dsi, esp_dsi_module);
