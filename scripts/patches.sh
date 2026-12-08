# shellcheck shell=bash
# Sourced by scripts/build.sh and scripts/build_esp32.sh: the patches of patches/<project>/ on
# a clone. Needs REPO and die() from the script that sources it.

# Bring the clone $1 to "HEAD + all patches in $2", or stop.
# Accepted states: HEAD plus the first k patches (k = 0..n, in file name order);
# the missing patches are applied. Anything else is an unexpected change.
# $3, optional: the name of an environment variable that must be 1 before a patch is applied
# (for a tree that is not this build's own, like an installed ESP-IDF). Without it the
# function stops and says what it would do; with all the patches already in place it goes on.
apply_patches() {
    local dir=$1 pdir=$2 consent=${3:-} name tmp k i n
    name=$(basename "$dir")
    local patches=()
    [[ -d $pdir ]] && mapfile -t patches < <(find "$pdir" -maxdepth 1 -name '*.patch' | sort)
    n=${#patches[@]}
    # Nothing may be staged: patches are applied to the work tree only.
    git -C "$dir" diff --cached --quiet || die "$dir has staged changes: see git -C $dir status"
    tmp=$(mktemp)
    for ((k = n; k >= 0; k--)); do
        # A copy of the real index keeps stat data and sparse-checkout bits.
        cp "$(git -C "$dir" rev-parse --absolute-git-dir)/index" "$tmp"
        for ((i = 0; i < k; i++)); do
            GIT_INDEX_FILE=$tmp git -C "$dir" apply --cached "${patches[i]}" 2>/dev/null || continue 2
        done
        GIT_INDEX_FILE=$tmp git -C "$dir" update-index -q --refresh >/dev/null || true
        # Work tree == HEAD + k patches: no diff against that index, no stray files.
        GIT_INDEX_FILE=$tmp git -C "$dir" diff --quiet &&
            [[ -z $(GIT_INDEX_FILE=$tmp git -C "$dir" ls-files --others --exclude-standard) ]] && break
    done
    rm -f "$tmp"
    ((k >= 0)) || die "$dir has changes that are not the patches in ${pdir#"$REPO"/}: see git -C $dir status"
    if ((k < n)) && [[ -n $consent && ${!consent:-} != 1 ]]; then
        printf 'would apply to %s (in place: every build that uses it gets them):\n' "$dir" >&2
        for ((i = k; i < n; i++)); do printf '  %s\n' "${patches[i]#"$REPO"/}" >&2; done
        die "set $consent=1 to apply them, or give a copy of that tree; to take them out later: git -C $dir checkout ."
    fi
    for ((i = k; i < n; i++)); do
        git -C "$dir" apply --check "${patches[i]}" ||
            die "${patches[i]#"$REPO"/} does not apply to $name $(git -C "$dir" rev-parse --short HEAD)"
        git -C "$dir" apply "${patches[i]}"
        echo "$name: applied $(basename "${patches[i]}")"
    done
    ((n == 0)) || echo "$name: $n patch(es) in place"
}
