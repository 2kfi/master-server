# DPMS brand guide

## Identity

| Field | Definition |
| --- | --- |
| Project name | **DP Master Server** |
| Short name | **DPMS** |
| Descriptor | ID Tech DP master-server implementation |
| Repository | [2kfi/master-server](https://github.com/2kfi/master-server) |
| Upstream lineage | [alterware/master-server](https://github.com/alterware/master-server) |

Use **DP Master Server** on first reference and **DPMS** afterward. Keep the descriptor factual: this is a server-discovery implementation for clients that speak the DP master-server protocol.

DPMS is the identity of this maintained fork. Do not describe it as the official AlterWare master server or imply that upstream maintainers endorse this fork.

## Mark

The original DPMS mark is available at `assets/brand/dpms-mark.svg`.

The mark represents a central registry node connected to the network. The dark field makes the symbol legible on both light and dark documentation backgrounds; the teal signal is the identifying accent.

Use the SVG directly where vector artwork is supported. Preserve its aspect ratio, colors, clear space, and rounded-square silhouette. Do not add shadows, gradients, outlines, or other effects. Do not recreate it with the upstream project's artwork.

**Minimum size:** 24 × 24 CSS pixels for the mark. At smaller sizes, use the text name instead.

## Visual tokens

| Token | Hex | Use |
| --- | --- | --- |
| Ink | `#101827` | Primary dark surface and mark background |
| Panel | `#1B293B` | Secondary dark surface |
| Signal | `#42D8C3` | Primary accent and active network signal |
| Text | `#EAF0F6` | Primary text on dark surfaces |
| Muted | `#98A8BC` | Secondary text and supporting labels |
| Light surface | `#F5F7FA` | Documentation and page backgrounds |

Keep the signal color as an accent rather than using it for large blocks of body text. Maintain readable contrast between text and its background.

## Typography and voice

Use the platform system sans-serif stack for headings and prose. Use a system monospace stack for commands, paths, environment variables, and protocol identifiers. The repository does not require a bundled font.

Write in a precise, operational style. Prefer concrete terms such as *UDP listener*, *heartbeat*, *registration limit*, and *server discovery*. Avoid marketing claims and unverified performance or availability promises.

## Naming and compatibility

- User-facing name: **DP Master Server**.
- Short reference: **DPMS**.
- Existing executable name: `alterware-master`.
- Existing container image: `ghcr.io/2kfi/master-server`.

The executable and image names are retained for compatibility with existing automation and deployments. Their names do not change the project's user-facing identity.

## Attribution and licensing

This fork retains its origin in `alterware/master-server`; see [FORK.md](FORK.md) and the repository's [LICENSE](../LICENSE). Keep upstream copyright and license notices intact when modifying or redistributing inherited code.

The DPMS name and SVG mark are newly authored for this fork. The GPL-3.0 license permits modifying and redistributing the covered project, subject to its terms; it does not grant rights to third-party trademarks. This guide therefore establishes a distinct downstream identity and does not reuse upstream logos or claim ownership of upstream names.
