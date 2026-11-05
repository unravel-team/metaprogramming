use axum::{body::Body, http::Request};
use http_body_util::BodyExt;
use rustlang_scaffold::{add, router};
use std::process::Command;
use tower::ServiceExt;

#[test]
fn addition_reports_overflow() {
    assert_eq!(add(2, 3), Some(5));
    assert_eq!(add(u64::MAX, 1), None);
}

#[tokio::test]
async fn health_is_json_and_unknown_routes_are_not_found() {
    let response = router()
        .oneshot(
            Request::builder()
                .uri("/health")
                .body(Body::empty())
                .unwrap(),
        )
        .await
        .unwrap();
    assert_eq!(response.status(), 200);
    assert_eq!(response.headers()["content-type"], "application/json");
    let body = response.into_body().collect().await.unwrap().to_bytes();
    assert_eq!(body.as_ref(), br#"{"status":"ok"}"#);

    let missing = router()
        .oneshot(
            Request::builder()
                .uri("/missing")
                .body(Body::empty())
                .unwrap(),
        )
        .await
        .unwrap();
    assert_eq!(missing.status(), 404);
}

#[test]
fn cli_information_never_starts_a_listener() {
    // An invalid address makes accidental service startup fail immediately.
    for flag in ["--version", "--help"] {
        let output = Command::new(env!("CARGO_BIN_EXE_rustlang"))
            .arg(flag)
            .env("HOST", "invalid address")
            .output()
            .unwrap();
        assert!(output.status.success(), "{:?}", output);
        let text = String::from_utf8(output.stdout).unwrap();
        if flag == "--version" {
            assert_eq!(text, format!("{}\n", rustlang_scaffold::VERSION));
        } else {
            assert!(text.contains("--version"));
            assert!(text.contains("serve"));
        }
    }
}
