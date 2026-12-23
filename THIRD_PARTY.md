# Third-party material

Everything in `skills/` is vendored unmodified from its upstream repository. Each entry names
the source, the commit the copy came from, and the licence the upstream ships. The licence
text is included inside each skill directory as `LICENSE`.

| Path | Upstream | Commit | Licence | Used for |
| --- | --- | --- | --- | --- |
| `skills/icon-system` | https://github.com/SkillMedev/brand-visual-identity (`skills/icon-system`) | `8b438821942c9651719926b86a4a66dd0c150cee` | MIT | The icon grid, keylines, stroke and optical-sizing rules the design reference is built on. |
| `skills/custom-icons` | https://github.com/JKc66/custom-icons-skill (`skills/`) | `626d4a16bb3e98ba4e8575c5e3dad1ff7c798e50` | MIT | Raster and vector asset pipeline, including palette and transparency handling and its validation scripts. |
| `skills/better-icons` | https://github.com/full-stack-skills/design-skills (`skills/better-icons`) | `92eb8c032de0c3c9200e6b3ec9bc30af20ffe768` | Apache-2.0 | Searching and retrieving icons from Iconify's libraries, for measuring how professional sets are built. |
| `skills/design-system-patterns` | https://github.com/wshobson/agents (`plugins/ui-design/skills/design-system-patterns`) | `1296653646d8c52d762f1cb9d7c05849e5b62ced` | MIT | Design tokens, theming architecture and how a system stays coherent at scale. |

## Runtime dependencies these skills pull in

| Name | Source | Licence | Used for |
| --- | --- | --- | --- |
| `skills` CLI (`npx skills`) | https://github.com/vercel-labs/skills | MIT | Discovering the skills above. Not needed to use the vendored copies. |
| `better-icons` CLI (optional) | https://www.npmjs.com/package/better-icons | Apache-2.0 | Only if `skills/better-icons` commands are run. |

## Artwork

The icon pack this project rebuilds is the owner's own. No third-party artwork, icon set or
font is redistributed in this repository. Icon sets that are measured for the design reference
(Lucide, Material Symbols and similar) are fetched at measurement time under their own licences
and are not committed.
