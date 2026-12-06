# KUKSA Databroker 0.7.1 vs 0.7.2, 2026-12-06

This is the comparison requested by [vxperiments #105](https://github.com/vxedge/vxperiments/issues/105).
It supplements, and does not replace, the published [exp-015 0.7.1 result](../kuksa-cases-2026-11-04).

The experiment source was unchanged: vxperiments commit `8713189417fb44a7d4704f1e35905c221b0cc1e6`,
exp-015 package `0.2.1`, package digest
`sha256:69111c13d29ff02cea6173e6e56c35e01bcf2f95897426ef5d1672a57699072f`. The exact frozen lock is
[`exp-015.vxp.lock`](exp-015.vxp.lock), SHA-256
`f9c922121862a8525f942235f807ace39726c0696a73f78d8f6193bf45165e1d`.

## Pinned images and outcome

| Image | Digest | Direct broker checks | vxvhal read/stream |
|---|---|---|---|
| Databroker 0.7.1 | `ghcr.io/eclipse-kuksa/kuksa-databroker@sha256:529d8c6d3cc223362667672978bcb8f92c4d356b25aedd336e7a2e004d7279bd` | passed | passed |
| Databroker 0.7.2 | `ghcr.io/eclipse-kuksa/kuksa-databroker@sha256:27a134f15e3caf79156c72434123babb26e9b80bd5423434c85061d074f74658` | passed | passed |

Both image payloads were copied by digest from the multi-architecture OCI images and run directly from their
extracted `/app/databroker` payload with VSS 6.0 metadata. The direct suite used the repository's pinned
`kuksa-client 0.6.0` v2 client and `--insecure` on localhost.

Direct checks passed for both versions:

- server info, `Vehicle.Speed` metadata, publish, get, and ordered subscribe (`51.5, 10, 20, 30, 40, 50`);
- signal-provider registration and three streamed temperature values;
- state-of-charge value above its VSS maximum rejected with `ERROR_CODE_INVALID_ARGUMENT`;
- actuation-provider claim, duplicate claim rejected with `ALREADY_EXISTS`, and actuation forwarded to the
  provider. On 0.7.2, silent, 1-second-slow, and error-answer providers all received the request and the
  northbound call returned immediately, matching the published 0.7.1 observation.

The vxvhal source was commit `7e4279c0f06d9b1de5ebc9658cf5b3d75e063ed6`. Its
`a_published_vss_speed_reaches_the_vhal_api_converted` test passed once against each broker: publish/read
conversion and the property stream both worked, with the unmapped-property and SetValues checks also passing.

The exp-015 campaign plan validated as one trial, one point, one repetition. A one-time full campaign attempt
using an isolated `/tmp` copy with only the broker digest changed reached gateway provisioning but failed before
the vehicle could start because this host's `vxedged` lacks `CAP_SYS_ADMIN`; teardown also cannot use `sudo` under
the host's `no new privileges` policy. No vx namespaces, links, processes, QEMU, or nft tables were left by the
attempt. Pre-existing exited `vx*` containers were preserved.

## 0.7.2 provider, authorization, and actuation changes

The direct `--insecure` runs validate wire compatibility, not JWT authorization. The security differences below
come from the [0.7.2 release notes](https://github.com/eclipse-kuksa/kuksa-databroker/releases/tag/0.7.2) and must be
covered by a secured follow-up before changing the platform pin:

| Area | 0.7.1 behavior | 0.7.2 behavior |
|---|---|---|
| Provider registration | An actuation scope could also allow provider registration. | An actuation-only northbound client must not register a provider; provider registration requires the provide scope. |
| Provide scope | One provide scope covered both data and actuation. | `provide:data` and `provide:actuation` can restrict the provider; existing `provide` keeps both capabilities. |
| Authorization paths | Scope-path regular expressions missed digits 2–9. | Scope paths accept digits 2–9. |
| Actuation request | The insecure wire behavior observed in the frozen run. | `ProvideActuationRequest` requires the provide scope; blocking/slow provider handling also received a DoS-resistance fix. |

The companion [vxparts #54](https://github.com/vxedge/vxparts/issues/54) evidence verifies the 0.7.2 multi-arch
digest and refreshed SBOM metadata (319 components versus 317 for 0.7.1). Its standard Podman build was likewise
blocked by this host's `newuidmap` restriction, so this comparison does not claim a completed part build.

The condensed command/output record is in [`transcript.txt`](transcript.txt).
