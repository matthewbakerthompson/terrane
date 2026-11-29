# Third-party notices

Terrane is under the PolyForm Shield License 1.0.0 (`LICENSE`). It ships
these, unmodified, each under its own terms, with the full text in
`LICENSES/`:

| What | Version | Where it ships | License | Text |
|---|---|---|---|---|
| Cytoscape.js | 3.34.1 | `80_APP/web/vendor/cytoscape.min.js` | MIT | `LICENSES/MIT-Cytoscape.txt` |
| dagre | 0.8.5 | `80_APP/web/vendor/dagre.min.js` | MIT | `LICENSES/MIT-dagre.txt` |
| cytoscape-dagre | 3.0.0 | `80_APP/web/vendor/cytoscape-dagre.js` | MIT | `LICENSES/MIT-cytoscape-dagre.txt` |
| elkjs (the Eclipse Layout Kernel) | 0.12.0 | `80_APP/web/vendor/elk.bundled.js` | EPL-2.0 | `LICENSES/EPL-2.0-elkjs.md` |
| maxGraph (`@maxgraph/core`) | 0.25.0 | `80_APP/web/vendor/maxgraph.min.js`, `80_APP/web/vendor/maxgraph.css` | Apache-2.0 | `LICENSES/Apache-2.0-maxGraph.txt` |
| Geist | Fontsource 5 | `80_APP/web/fonts/geist-*` | OFL-1.1 | `LICENSES/OFL-1.1-Geist.txt` |
| Geist Mono | Fontsource 5 | `80_APP/web/fonts/geist-mono-*` | OFL-1.1 | `LICENSES/OFL-1.1-Geist-Mono.txt` |
| Libre Franklin | Fontsource 5 | `80_APP/web/fonts/libre-franklin-*` | OFL-1.1 | `LICENSES/OFL-1.1-Libre-Franklin.txt` |
| Simple Icons, the marks `map.json` names | 16.34.0 | `80_APP/web/icons/brands/` | CC0-1.0 | `LICENSES/CC0-1.0-Simple-Icons.md` |
| AWS Architecture Icons | 07312026 | `80_APP/web/icons/aws/` | AWS's published terms | `LICENSES/LicenseRef-AWS-Architecture-Icons.txt` |
| Azure Public Service Icons | V24 | `80_APP/web/icons/azure/` | Microsoft's published terms | `LICENSES/LicenseRef-Azure-Public-Service-Icons.txt` |
| Google Cloud icons | core products and categories | `80_APP/web/icons/gcp/` | Google's published terms | `LICENSES/LicenseRef-Google-Cloud-Icons.txt` |
| Lucide, the icons the chrome, Icon tiles and Add's kinds draw | the paths as copied, 2026 | `80_APP/web/canvas/own-icons.js`, `80_APP/web/canvas/kind-icons.js`, inline in `80_APP/web/index.html`, `80_APP/web/app.js` and `50_ENGINE/terrane/draw/shapes.py` | ISC | `LICENSES/ISC-Lucide.txt` |

In the installed package the same files sit under `terrane/shipped/web/`.
A provider's or vendor's mark names its product on a diagram and nothing
more; each mark is its owner's trademark. `80_APP/web/icons/CREDITS.md`
says which marks are shipped and which are left out, and why.

## Framework outlines

`22_FRAMEWORKS/` holds the structure of the frameworks a capability is
placed in (in the package, `terrane/shipped/22_FRAMEWORKS/`). Each file
says where it came from and what it reproduces; none reproduces a
framework's content beyond its terms.

- **BIAN Service Landscape 14.0.0**, by BIAN e.V., published openly at
  bian.org and github.com/bian-official/public: business areas, business
  domains and service domains, with their one-line descriptions, control
  records, behavior qualifiers and service operation names. No API schema
  content.
- **CRI Profile 2.0**, by the Cyber Risk Institute: identifiers only, as
  NIST's Cybersecurity Framework 2.0 Reference Tool publishes the Profile's
  mapping, with NIST CSF 2.0's function and category names, which as a US
  Government work are in the public domain. No CRI statement text; the
  Profile is a free download from cyberriskinstitute.org.
- **ITIL 4** (PeopleCert), **DAMA-DMBOK 2** (DAMA International), **APQC
  Process Classification Framework 7.4** (APQC) and **COBIT 2019** (ISACA):
  practice, knowledge-area, category and objective names only, as each
  publisher's own table of contents prints them. Each name is its
  publisher's; nothing else of these works is reproduced.
