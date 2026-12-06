#!/usr/bin/env bash
# Explicit local tagging and registry publication. Never called by normal gates.
set -Eeu -o pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
action=${1:-}
[[ $action == release || $action == publish ]] || { echo "usage: publish.sh {release|publish}" >&2; exit 2; }
root=$(git rev-parse --show-toplevel 2>/dev/null) || { echo "Release requires standalone Git repository." >&2; exit 2; }
[[ $root == "$(pwd -P)" ]] || { echo "Release requires standalone project root." >&2; exit 2; }
clean() {
    [[ -z $(git status --porcelain --untracked-files=all) ]] || { echo "Release requires clean committed state." >&2; exit 2; }
}
clean
version=$(bash scripts/release.sh build-version)
tag="v$version"
if [[ $action == publish ]]; then
    name=$(awk -F '"' '/^name = / { print $2; exit }' Cargo.toml)
    [[ -n $name && $name != rustlang-scaffold ]] || { echo "Set a unique package name in Cargo.toml before publishing." >&2; exit 2; }
    [[ -n ${CARGO_REGISTRY_TOKEN:-} ]] || { echo "CARGO_REGISTRY_TOKEN is required." >&2; exit 2; }
    git rev-parse --verify --quiet "$tag^{tag}" >/dev/null &&
        [[ $(git rev-parse "$tag^{commit}") == "$(git rev-parse HEAD)" ]] ||
        { echo "Annotated $tag must identify current HEAD." >&2; exit 2; }
else
    if git rev-parse --verify --quiet "refs/tags/$tag" >/dev/null; then
        echo "$tag already exists." >&2
        exit 2
    fi
fi
make --no-print-directory build
clean
if [[ $action == release ]]; then
    git -c tag.gpgsign=false tag --annotate "$tag" --message "Release $tag"
    exit
fi

# Stage release metadata without rewriting the development manifest or lock.
# Keep the staged source after publication so the owner can inspect it.
stage="dist/release"
rm -rf -- "$stage"
mkdir -p "$stage"
cp -R src tests "$stage/"
cp Cargo.toml Cargo.lock VERSION LICENSE README.md rust-toolchain.toml "$stage/"
awk -v version="$version" '
    !done && /^version = / { print "version = \"" version "\""; done=1; next }
    { print }
' Cargo.toml > "$stage/Cargo.toml"
awk -v name="$name" -v version="$version" '
    /^\[\[package\]\]/ { own=0 }
    $0 == "name = \"" name "\"" { own=1 }
    own && /^version = / { print "version = \"" version "\""; own=0; next }
    { print }
' Cargo.lock > "$stage/Cargo.lock"
printf 'fn main() { println!("cargo:rustc-env=SCAFFOLD_VERSION=%s"); }\n' "$version" > "$stage/build.rs"
# --allow-dirty applies only to the generated tree; clean source was required above.
cargo publish --locked --manifest-path "$stage/Cargo.toml" --allow-dirty
