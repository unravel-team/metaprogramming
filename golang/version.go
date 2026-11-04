// Package scaffold exposes the build's version without requiring a checkout.
package scaffold

import (
	_ "embed"
	"strings"
)

//go:embed VERSION
var baseVersion string

// Version is injected by the build recipe. Direct go builds retain an explicit fallback.
var Version string

// BuildVersion returns the embedded version, never a runtime Git query.
func BuildVersion() string {
	if Version != "" {
		return Version
	}
	return strings.TrimSpace(baseVersion) + ".0-unknown"
}
