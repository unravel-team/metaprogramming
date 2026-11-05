use axum::{Json, Router, routing::get};
use serde::Serialize;

/// The version embedded at build time. It never needs Git at runtime.
pub const VERSION: &str = env!("SCAFFOLD_VERSION");

/// Add unsigned integers, returning None when their sum exceeds u64.
pub fn add(left: u64, right: u64) -> Option<u64> {
    left.checked_add(right)
}

#[derive(Serialize)]
struct Health {
    status: &'static str,
}

/// Create the HTTP application without opening a listener or database.
pub fn router() -> Router {
    // [tag:health-route] Fly and local probes use the same health endpoint.
    Router::new().route("/health", get(|| async { Json(Health { status: "ok" }) }))
}
