#!/bin/sh
# Build GNU bash 5.3.20. Linux builds require musl (the alpine image in CI).
# macOS builds link the system libSystem and the bundled readline.
set -eu

usage() {
    printf '%s\n' "Usage: build_static_bash.sh linux-x64|linux-arm64|macos-x64|macos-arm64" >&2
    exit 2
}

if [ "$#" -ne 1 ]; then
    usage
fi

target="$1"
case "$target" in
    linux-x64 | linux-arm64 | macos-x64 | macos-arm64) ;;
    *) usage ;;
esac

case "$target" in
    linux-x64) machine="x86_64" ;;
    linux-arm64) machine="aarch64" ;;
    macos-x64) machine="x86_64" ;;
    macos-arm64) machine="arm64" ;;
esac

if [ "$(uname -m)" != "$machine" ]; then
    printf '%s\n' "This host is $(uname -m), not ${machine}." >&2
    exit 1
fi

case "$target" in
    linux-*)
        if [ ! -e /lib/ld-musl-x86_64.so.1 ] && [ ! -e /lib/ld-musl-aarch64.so.1 ]; then
            printf '%s\n' "Linux bash is built with musl. Run this script in alpine." >&2
            exit 1
        fi
        ;;
esac

if command -v apk >/dev/null 2>&1; then
    apk add --no-cache build-base bison curl ncurses-dev ncurses-static patch tar
fi

for tool in curl patch tar make; do
    if ! command -v "$tool" >/dev/null 2>&1; then
        printf '%s\n' "Missing ${tool}." >&2
        exit 1
    fi
done

script_dir=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
root=$(CDPATH='' cd -- "${script_dir}/.." && pwd)
work="${root}/build/static-bash/${target}"
sums="${script_dir}/bash-5.3.sha256"
rm -rf "$work"
mkdir -p "$work"
cd "$work" || exit 1

download() {
    name="$1"
    url="$2"
    curl -fsSL --retry 3 -o "$name" "$url"
    expected=$(awk -v wanted="$name" '$2 == wanted { print $1; exit }' "$sums")
    if [ -z "$expected" ]; then
        printf '%s\n' "No SHA-256 published for ${name}." >&2
        exit 1
    fi
    if command -v sha256sum >/dev/null 2>&1; then
        actual=$(sha256sum "$name" | awk '{ print $1 }')
    else
        actual=$(shasum -a 256 "$name" | awk '{ print $1 }')
    fi
    if [ "$actual" != "$expected" ]; then
        printf '%s\n' "SHA-256 mismatch for ${name}." >&2
        exit 1
    fi
}

download bash-5.3.tar.gz "https://ftp.gnu.org/gnu/bash/bash-5.3.tar.gz"
tar -xzf bash-5.3.tar.gz
src="${work}/bash-5.3"
index=1
while [ "$index" -le 20 ]; do
    patch_name=$(printf 'bash53-%03d' "$index")
    download "$patch_name" "https://ftp.gnu.org/gnu/bash/bash-5.3-patches/${patch_name}"
    patch -d "$src" -p0 <"$patch_name"
    index=$((index + 1))
done

cd "$src" || exit 1
case "$target" in
    linux-*)
        ./configure --enable-static-link --without-bash-malloc
        ;;
    macos-*)
        ./configure --without-bash-malloc
        ;;
esac
jobs=$(getconf _NPROCESSORS_ONLN 2>/dev/null || printf '%s' 2)
make -j"$jobs"
cp bash "${work}/bash-${target}"
chmod 755 "${work}/bash-${target}"
if command -v sha256sum >/dev/null 2>&1; then
    sha256sum "${work}/bash-${target}"
else
    shasum -a 256 "${work}/bash-${target}"
fi
printf '%s\n' "Built ${work}/bash-${target}"
