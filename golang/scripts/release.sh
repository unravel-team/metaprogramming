#!/usr/bin/env bash
# [tag:go-tag-release] Go module versions publish through annotated VCS tags.
set -Eeu -o pipefail

root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
version_file="$root/VERSION"
module_file="$root/go.mod"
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

validate_module() {
	local version=$1
	local major module_path
	IFS=. read -r major _ <<<"$version"
	module_path=$(awk '$1 == "module" { print $2; exit }' "$module_file")
	if [[ -z $module_path ]]; then
		echo "go.mod must declare a module path." >&2
		exit 2
	fi
	if ((major >= 2)) && [[ $module_path != */v"$major" ]]; then
		echo "Go v$major releases require go.mod module path ending in /v$major." >&2
		exit 2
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
	validate_module "$next"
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
validate-module)
	(($# == 2)) || { echo "validate-module requires a version." >&2; exit 2; }
	[[ $2 =~ ^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$ ]] || { echo "Release version requires a known Git commit count." >&2; exit 2; }
	validate_module "$2"
	;;
*)
	echo "usage: release.sh {version|build-version|major|minor|validate-module} [version]" >&2
	exit 2
	;;
esac
