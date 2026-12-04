# Icons and whose they are

The marks in this folder are the providers' and vendors' own, shipped as a curated subset so a
technology service or a bought system can carry the mark its reader already knows. `map.json`
says which file a name or a kind of component points at; `50_ENGINE/terrane/icons.py` does the matching;
`80_APP/tools/curate_icons.py` made the subset from the packages named below, which are theirs to
distribute and so are not in this repository. The provider icons are copied unmodified; the vendor
marks carry their brand color as a fill. Each set's terms, as published where it was taken from:

## AWS Architecture Icons, release 07312026 (Icon-package_07312026.zip, 14.0 MB)

Source: https://aws.amazon.com/architecture/icons/

AWS publishes the icons for customers and partners to use in architecture diagrams; the package's guidelines ask that icons are not modified or used to imply endorsement. The marks remain AWS's.

## Azure Public Service Icons V24 (Azure_Public_Service_Icons_V24.zip, 1.0 MB)

Source: https://learn.microsoft.com/en-us/azure/architecture/icons/

"Microsoft permits the use of these icons in architectural diagrams, training materials, or documentation. You can copy, distribute, and display the icons only for the permitted use unless granted explicit permission by Microsoft. Microsoft reserves all other rights."

## Google Cloud product and category icons (core-products-icons.zip, 319 KB; category-icons.zip, 796 KB)

Source: https://cloud.google.com/icons

Google publishes the icons for use in architecture diagrams of Google Cloud solutions; they are not to be altered, and the marks remain Google's.

## Simple Icons 16.34.0, the marks named in map.json

Source: https://simpleicons.org/

The SVG files are released under CC0 1.0 by the Simple Icons project; each mark is the trademark of its owner, and its use here is to name the vendor's product on a diagram, nothing more. Each file is given the brand color the collection records for it as a fill, since the files carry none.

## What is not here

ServiceNow, Workday, Collibra, Pegasystems, Experian, Onfido and NICE keep their marks out of
redistributable collections, so no file of theirs is shipped. A bought system from one of them
names its vendor in the technology line under its name instead, which says the same thing in words.

The collection no longer lists these marks, which is how it records one withdrawn at its
owner's request, so they are not shipped either, whatever the file server still serves:
adobe, alteryx, amazonaws, docusign, informatica, microsoft, microsoftazure, mulesoft, oracle, powerbi, salesforce, slack, tableau, twilio.

## The whole sets

Beside the curated subset, `80_APP/tools/widen_icons.py` adds the rest of what each provider publishes, so
anything with a mark can be sketched with: every AWS service and resource icon of the release named
above, the Azure Public Service Icons V25 (Azure_Public_Service_Icons_V25.zip, 1.0 MB), Google Cloud's
product icons (core-products-icons.zip and google-cloud-legacy-icons.zip, 2.2 MB, from
https://cloud.google.com/icons) and the Simple Icons collection 16.34.0 as its npm package lists it. The
terms are each set's own, as above: the provider icons copied unmodified, the vendor marks given the
brand color the collection records. `titles.json` says what each is called.

Three more sets joined them on 2026-12-03. The general icons a shape carries on its tile are Lucide's
(lucide-static 1.87.0, ISC, https://lucide.dev), kept in `canvas/own-icons.js`. The Kubernetes icons
(`brands/k8s-*`) are the Kubernetes community's (https://github.com/kubernetes/community/tree/main/icons,
Apache 2.0), unlabeled where it publishes one so. The Oracle Cloud icons (`brands/oci-*`) are redrawn
from Oracle's own OCI Style Guide for Drawio (OCI-Style-Guide-for-Drawio.zip, 7.0 MB, from
https://docs.oracle.com/en-us/iaas/Content/General/Reference/graphicsfordiagrams.htm), which Oracle
publishes for drawing architecture diagrams of Oracle Cloud; it publishes no SVG files, so each is its
library entry's paths written as one. The marks remain Oracle's. Cisco publishes its network icons as
pictures and slides and not as SVG, so none of its are here. The network symbols (`brands/net-*`, a router, a switch, a firewall) are the Affinity
set's square blue symbols (https://github.com/ecceman/affinity), released into the public domain under the
Unlicense, and stand where Cisco's would.
