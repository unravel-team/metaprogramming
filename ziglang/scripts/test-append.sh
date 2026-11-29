#!/usr/bin/env bash
# Copyright (C) 2026 Unravel.tech, Vedang Manerikar
set -eu

cli=$1
version=$2
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT

invalid() {
    local status=0
    "$cli" --unknown || status=$?
    [[ $status == 2 ]]
}

invalid 2>"$tmp/error"
printf 'prefix\n%s\n' "$version" >"$tmp/expected"
cat "$tmp/error" >>"$tmp/expected"

# Share a seekable descriptor at EOF without O_APPEND: some kernels
# honor O_APPEND even for positional writes, masking an offset-zero bug.
{
    printf 'prefix\n'
    "$cli" --version
    invalid 2>&1
} >"$tmp/actual"

cmp "$tmp/expected" "$tmp/actual"
