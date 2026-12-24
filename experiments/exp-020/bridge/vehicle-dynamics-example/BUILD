load("@rules_cc//cc:defs.bzl", "cc_library")
load("@rules_rust//rust:defs.bzl", "rust_binary")

cc_library(
    name = "vehicle_gen_cpp",
    srcs = ["vehicle_gen.cpp"],
    hdrs = ["vehicle_gen.h"],
    implementation_deps = ["//score/mw/com/rust/score_com_cpp_bridge:register_interface"],
    deps = ["//score/mw/com"],
    alwayslink = True,
)

rust_binary(
    name = "vehicle-dynamics-example",
    srcs = ["main.rs"],
    features = ["link_std_cpp_lib"],
    deps = [
        ":vehicle_gen_cpp",
        "//score/mw/com/rust:score_com",
        "@score_baselibs//score/log_rust/score_log",
    ],
)
