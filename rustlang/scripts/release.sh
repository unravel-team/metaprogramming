#!/usr/bin/env bash
# Commit-count versions for the standalone Rust scaffold.
set -Eeu -o pipefail

root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
version_file="$root/VERSION"
base_pattern='^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$'

read_base() {
	local version
	version=$(<"$version_file")
	if [[ ! $version =~ $base_pattern ]]; then
		echo "VERSION must contain major.minor only." >&2
		exit 2
	fi
	printf '%s\n' "$version"
}

version() {
	local base count
	base=$(read_base)
	if [[ $(git -C "$root" rev-parse --is-shallow-repository 2>/dev/null) == false ]] &&
		count=$(git -C "$root" rev-list --count HEAD 2>/dev/null) && [[ $count =~ ^[1-9][0-9]*$ ]]; then
		printf '%s.%s\n' "$base" "$count"
	else
		echo "Version patch unknown: full Git history and a committed HEAD are required." >&2
		printf '%s.0-unknown\n' "$base"
	fi
}

bump() {
	local current major minor next
	current=$(read_base)
	IFS=. read -r major minor <<<"$current"
	case $1 in
	major) ((major += 1)); minor=0 ;;
	minor) ((minor += 1)) ;;
	esac
	next="$major.$minor"
	printf '%s\n' "$next" >"$version_file"
	printf '%s\n' "$next"
}

case ${1:-} in
version|build-version|major|minor)
	(($# == 1)) || { echo "$1 takes no arguments." >&2; exit 2; }
	if [[ $1 == version ]]; then version
	elif [[ $1 == build-version ]]; then
		value=$(version)
		[[ $value != *-unknown ]] || { echo "Build requires full Git history; use a complete checkout." >&2; exit 2; }
		printf '%s\n' "$value"
	else bump "$1"; fi
	;;
*)
	echo "usage: release.sh {version|build-version|major|minor}" >&2
	exit 2
	;;
esac
