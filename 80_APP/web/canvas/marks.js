/* The mark each name of a text carries: a product's own logo, or a plain
 * icon for a thing any provider has. Pure functions on `window.TerraneMarks`,
 * loaded before canvas.js, touching no page and nothing of app.js's.
 *
 * A name is looked up in the words `icons/map.json` points at each mark with,
 * which are how people say a product ("s3", "postgres", "blob"), and then in
 * the marks' own titles. The titles alone were not enough, and too much:
 * nothing is titled Postgres, and Azure titles marks Users, Cache and Load
 * Balancer, so an AWS diagram's load balancer was drawn as Azure's.
 *
 * So the names are read together. A name that is one provider's product says
 * whose diagram it is; where they all say the same one, a load balancer or a
 * database is that provider's. Otherwise such a name is nobody's, and has a
 * plain icon.
 */

(function () {
  "use strict";

  var SETS = ["aws", "azure", "gcp"], CLOUDS = { aws: "AWS", azure: "Azure", gcp: "GCP" };

  //: What any provider has, by the plain names a person gives it: the kind
  //: of component it is, which `map.json` has each provider's mark for, and
  //: its plain icon. People are nobody's product, so they have no kind.
  var COMMON = bag();
  function common(names, kind, icon) { names.split("|").forEach(function (n) { COMMON[n] = { kind: kind, icon: icon }; }); }
  common("users|customers|clients|people|team|teams|groups", "", "users");
  common("user|customer|admin|administrator|operator|person", "", "user");
  common("client", "", "monitor");
  common("browser|web browser|web client", "", "app-window");
  common("mobile|mobile app|mobile client|phone", "", "smartphone");
  common("internet|web", "", "globe");
  common("server|web server|app server|application server|worker|host", "", "server");
  common("email|mail", "", "mail");
  common("notification|notifications|alert|alerts", "", "bell");
  common("load balancer|application load balancer|network load balancer|load balancing", "load-balancer", "split");
  common("database|sql database|relational database", "relational-db", "database");
  common("cache", "cache", "database-zap");
  common("queue|message queue", "message-queue", "list-ordered");
  common("cdn|content delivery network", "cdn", "globe");
  common("dns", "dns", "signpost");
  common("firewall|network firewall", "firewall", "brick-wall-shield");
  common("waf|web application firewall", "waf", "brick-wall-shield");
  common("vpc|virtual network|private network|virtual private cloud", "vpc", "network");
  common("secrets manager|secret manager|secrets", "secrets-manager", "key-round");
  common("kms|key management|key management service", "kms", "key-round");
  common("iam|identity and access management", "iam", "key-round");
  common("machine learning", "ml-platform", "brain-circuit");
  common("container registry", "container-registry", "package");
  // Everyone has one, and only the first is called by its plain name.
  common("api gateway", "api-gateway", "aws/api-gateway");
  common("object storage|storage", "object-store", "hard-drive");
  common("function|functions", "function", "square-function");
  common("container|containers", "", "container");
  common("backup|backups", "backup", "archive");
  common("subnet", "subnet", "network");
  common("network", "", "network");
  common("monitoring|monitor|metrics", "observability", "activity");
  common("log|logs|logging", "", "logs");
  common("search", "", "search");
  common("analytics|dashboard|dashboards", "", "chart-bar");
  common("security", "", "shield");
  common("api|apis", "", "webhook");

  //: Words that are a product's or a mark's title and an ordinary name first:
  //: a box so named is that provider's only on that provider's diagram, and
  //: says nothing of whose the diagram is.
  var ORDINARY = bag();
  function ordinary(names) { names.split("|").forEach(function (n) { ORDINARY[n] = true; }); }
  ordinary("activate|administration|ai services|api management|arc|artifact|bastion|batch|billing|budgets|"
    + "catalog|certificate manager|chatbot|client vpn|cloud apis|cloud domains|cloud generic|cloud network|"
    + "cognitive|config|connect|connectors|container apps|control tower|data center|debugger|detective|"
    + "devops|disks|file|files|forecast|function app|group|home|inspector|interconnect|internet gateway|"
    + "iq|job|launcher|limits|local|location|log analytics|managed identities|managed identity|"
    + "managed streaming|management group|marketplace|migrate|nat gateway|node|nova|onboarding|openai|"
    + "openai api|organizations|panorama|permissions|personalize|policy|private link|private subnet|"
    + "profiler|project|projects|public subnet|q|quick|quota|quotas|resource group|role|secret|"
    + "security hub|shield|signer|simple queue|simple storage|site to site vpn|static web|storage account|"
    + "storage queue|subscription|support|sustainability|systems manager|trace|traffic manager|transcribe|"
    + "transfer|transform|transit gateway|translate|virtual machine|virtual network gateway|virtual wan|"
    + "vpc endpoint|vpn|vpn gateway|workflow|workflows|workspaces");
  //: And the vendors named for everyday words, which a box, a step or a table
  //: carries for the word: Tasks, Make, Session.
  ordinary("abstract|academia|agora|alchemy|allegro|anaconda|answer|ant|apostrophe|arrow|astra|astral|"
    + "audacity|await|backbone|bamboo|bat|beats|bento|billboard|bit|black|blackberry|blueprint|"
    + "boost|boots|bower|brave|breaker|bricks|buddy|buffer|bun|canonical|canvas|capacitor|"
    + "caterpillar|chai|charles|chase|chef|cinnamon|clerk|cockpit|coda|coder|comma|composer|"
    + "concourse|craftsman|crayon|crowdsource|crystal|cucumber|cultura|cursor|dart|dash|delta|"
    + "deluge|discourse|discover|doctrine|dolphin|drizzle|eagle|educative|effect|eight|element|"
    + "elementary|elixir|elm|embark|express|falcon|fandom|fathom|fig|fila|filament|fing|flat|"
    + "flipboard|flood|fluke|flux|fluxer|fossa|framework|freelancer|fresh|frigate|genius|geode|gin|"
    + "glance|glass|glide|glitch|globus|grav|greenhouse|grunt|guilded|gulp|harbor|headspace|helium|"
    + "helix|hermes|hive|homepage|honey|honor|houdini|hyper|hypothesis|immer|indeed|inertia|infuse|"
    + "ingress|inquirer|insomnia|instructure|jasmine|jordan|just|keeper|keystone|kick|kit|launchpad|"
    + "leaflet|less|lightning|linear|lit|literal|locust|loom|loop|loops|lucid|lumen|magic|make|"
    + "marko|matrix|max|maze|medium|medusa|mercurial|messenger|meta|meteor|metro|minds|mini|mix|"
    + "modal|monster|mumble|mural|nebula|neon|neptune|note|nuke|observable|octave|optimism|orange|"
    + "org|origin|otto|outline|overcast|oxygen|packer|paddle|pandora|pantheon|passport|penny|"
    + "persistent|photon|picnic|pinboard|planet|plume|poetry|polygon|posit|presto|prettier|"
    + "prevention|prism|progress|proton|protractor|puma|quasar|quest|racket|railway|rainmeter|ram|"
    + "ray|razor|reason|recoil|red|reflex|relay|remark|remix|render|renew|renovate|replicate|"
    + "resend|rich|rider|rime|ring|ripple|rive|rook|roots|rye|safari|sage|sanity|saturn|scalar|"
    + "scratch|session|shadow|sharp|shortcut|skeleton|sketch|sky|slides|smart|socket|solid|sonar|"
    + "spaceship|spectrum|sphinx|spine|steam|stencil|stimulus|storm|stylus|sway|swift|swiper|"
    + "symphony|tails|talent|tangled|task|teal|telegraph|textual|things|threads|tide|tile|tilt|"
    + "toll|tower|transmission|trove|turbo|twenty|unstop|uphold|vector|vega|velocity|virgin|warp|"
    + "watchtower|wave|wire|wise|wish|workplace|yarn");
  ordinary("actual budget|agent skills|app store|better auth|bio link|campaign monitor|cash app|change detection|"
    + "contactless payment|conventional commits|custom ink|data pipeline|development containers|event store|"
    + "game developer|great learning|home assistant|image toolbox|internet archive|leader price|"
    + "material design|open access|open badges|product hunt|semantic web|simple analytics|source engine|"
    + "standard resume|subtitle edit|super user|the conversation|the register|web awesome");

  //: What may follow a product's name and leave it that product: an S3
  //: bucket, a Redis cluster. Only after a word `map.json` knows, so that
  //: an Orders database is not looked for as a product named Orders.
  var THING = /\s+(bucket|cluster|queue|topic|stream|function|table|database|db|cache|instance|storage|service)s?$/;

  //: Products asked for by their names in full, or by letters no mark is
  //: titled with.
  var LONG_NAMES = { simplestorageservice: "s3", elasticcomputecloud: "ec2", relationaldatabaseservice: "rds",
    elastickubernetesservice: "eks", elasticcontainerservice: "ecs", simplequeueservice: "sqs",
    simplenotificationservice: "sns", elasticloadbalancing: "elb", virtualprivatecloud: "vpc",
    kubernetesservice: "aks", kubernetesengine: "gke", ses: "simpleemailservice", vertexai: "vertex" };

  function plain(s) { return String(s || "").toLowerCase().replace(/[^a-z0-9]+/g, ""); }
  // Whether a name is an ordinary one, however it is spaced: a mark's file is
  // `virtual-network` and its title Virtual Network.
  var EVERYDAY = bag();
  Object.keys(COMMON).concat(Object.keys(ORDINARY)).forEach(function (n) { EVERYDAY[plain(n)] = true; });
  function everyday(name) { return EVERYDAY[plain(name)] === true; }
  function slug(s) { return String(s || "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, ""); }
  // A name without whose it is; never nothing, or every mark that is only a
  // provider's word (`.NET`, once `net` was taken off) was a match for it.
  function bare(s) {
    var p = plain(s);
    return p.replace(/^(amazon|aws|azure|microsoft|googlecloud|google|gcp|oraclecloud|oci|kubernetes|k8s|cisco|network|net)/, "") || p;
  }
  function setOf(icon) { return icon.slice(0, icon.indexOf("/")); }

  /* Everything a name can find, once for a text: `marks`, for each provider,
   * the marks by what they are called; `sure` where the name alone says whose
   * it is, `alone` where it is enough for a mark with nothing else to go by;
   * and the vendors' by theirs. */
  function indexed(products, words) {
    var out = { marks: { aws: bag(), azure: bag(), gcp: bag() }, kinds: { aws: {}, azure: {}, gcp: {} }, brands: bag(), known: bag() };
    var note = function (table, name, icon, sure, alone) {
      var key = plain(name);
      if (!key) return;
      icon = bared(icon);
      if (!table[key]) table[key] = { icon: icon, sure: false, alone: false };
      if (everyday(name) || table[key].icon !== icon) return;
      if (sure) table[key].sure = true;
      if (sure || alone) table[key].alone = true;
    };
    SETS.forEach(function (set) {
      var own = ((words || {}).providers || {})[CLOUDS[set]] || {};
      out.kinds[set] = own.kinds || {};
      Object.keys(own.names || {}).forEach(function (n) {
        note(out.marks[set], n, own.names[n], true);
        out.known[plain(n)] = true;
      });
    });
    Object.keys((words || {}).vendors || {}).forEach(function (n) {
      var icon = words.vendors[n];
      if (setOf(icon) === "brands") { out.brands[plain(n)] = bared(icon); out.known[plain(n)] = true; }
    });
    products.forEach(function (p) {
      var set = setOf(p.icon), name = String(p.name || "");
      if (out.marks[set]) {
        // A mark the library names no product for is its provider's by one
        // coined word (Firestore) or Google's own way of naming; in several
        // plain ones (Data Pipeline, Service Catalog) it is anyone's. Azure's
        // titles are plain words throughout.
        var coined = (set === "gcp" || (set === "aws" && /^(Amazon|AWS)\s/.test(name)))
          && (!/\s/.test(p.short) || /^Cloud\s/.test(p.short));
        note(out.marks[set], p.short, p.icon, !!p.kind, coined);
        note(out.marks[set], bare(p.icon.split("/")[1]), p.icon, !!p.kind, coined && !/\s/.test(p.short));
      } else if (!/^brands\/(net|oci|k8s|google|amazon|microsoftazure)/.test(p.icon)) {
        [plain(name.replace(/^Apache\s+/, "")), plain(name)].forEach(function (key) {
          if (key && !out.brands[key]) out.brands[key] = p.icon;
        });
      }
    });
    return out;
  }
  function bag() { return Object.create(null); }
  function said(name) { return String(name || "").trim().toLowerCase().replace(/[\s_-]+/g, " "); }

  // The ways a name may be a product's: as it is, and one of several; each
  // side of its brackets, `Orders (RDS)`; and without the thing it is one of.
  function readings(name) {
    var whole = said(name), out = [{ word: whole, whole: true }];
    var brackets = /^(.*?)\s*\(([^()]+)\)$/.exec(whole);
    if (brackets) out.push({ word: brackets[2] }, { word: brackets[1] });
    if (THING.test(whole)) out.push({ word: whole.replace(THING, "") });
    return out.reduce(function (all, r) {
      return all.concat(r, /[^s]s$/.test(r.word) ? [{ word: r.word.slice(0, -1), whole: r.whole }] : []);
    }, []);
  }

  // The provider a name says outright: `Azure Monitor`, `AWS account`.
  function providerSaid(name) {
    var hit = /^(amazon|aws|azure|microsoft azure|google cloud|gcp)\b\s*/i.exec(String(name || "").trim());
    if (!hit) return null;
    var word = hit[1].toLowerCase();
    return { set: /azure/.test(word) ? "azure" : /^g/.test(word) ? "gcp" : "aws", rest: name.trim().slice(hit[0].length) };
  }

  // The mark a name has of a provider's, the surest of its readings first.
  function provided(index, set, name) {
    var all = readings(name), first = null;
    for (var i = 0; i < all.length; i += 1) {
      var key = plain(all[i].word), hit = index.marks[set][LONG_NAMES[key] || key];
      if (hit && LONG_NAMES[key]) hit = { icon: hit.icon, sure: true, alone: true };
      // A letter or two is nobody's unless people say it so: Azure titles a
      // mark `A`, and a box named A is a box.
      if (!hit || !(index.known[key] || (all[i].whole && key.length > 2))) continue;
      if (hit.sure) return hit;
      first = first || hit;
    }
    return first;
  }

  function branded(index, name, general) {
    var all = readings(name);
    // Its singular is not looked for either: Canvas is no Canva.
    if (everyday(name) && !index.known[plain(name)]) return "";
    for (var i = 0; i < all.length; i += 1) {
      var key = plain(all[i].word), icon = index.brands[key];
      if (!icon || key.length < 3) continue;
      if (index.known[key]) return icon;
      // A vendor whose name is a plain word is not what a box so named means.
      if (all[i].whole && !everyday(all[i].word) && !general[slug(all[i].word)]) return icon;
    }
    return "";
  }

  // The providers a name is a product of, by its name alone: `how` is `sure`
  // or `alone`.
  function ofProviders(index, name, how) {
    if (everyday(name)) return [];
    return SETS.filter(function (set) { var hit = provided(index, set, name); return hit && hit[how]; });
  }

  /* The one asked for, as Eraser and others name icons (`aws-ec2`,
   * `aws-simple-storage-service`, `aws-vpc`): the provider first, then the
   * product by its name, its file's name or its initials. */
  function askedFor(products, general, asked) {
    var name = String(asked).trim().toLowerCase(), word = slug(name);
    var set = (/^(aws|azure|gcp|oci|k8s|cisco|net)-/.exec(name) || [])[1] || "";
    // By a plain word and no provider, the general icon of that name comes
    // before a vendor whose name is the word: `icon: box` is a box, and
    // `icon: x` a cross.
    if (!set && general[word]) return word;
    var want = bare(name), exact = plain(name.replace(/^(aws|azure|gcp)-/, "$1/"));
    want = LONG_NAMES[want] || want;
    var mine = products.filter(function (p) {
      if (!set) return true;
      // Asked for as Cisco's, a network's own symbol: Cisco publishes none to ship.
      if (set === "cisco" || set === "net") return p.icon.indexOf("brands/net-") === 0;
      return set === "oci" || set === "k8s" ? p.icon.indexOf("brands/" + set + "-") === 0 : p.icon.indexOf(set + "/") === 0;
    });
    var initials = function (p) {
      return String(p.name || "").replace(/^(Amazon|AWS|Azure|Google Cloud|Google)\s+/, "").split(/[^A-Za-z0-9]+/)
        .map(function (w) { return w.charAt(0); }).join("").toLowerCase();
    };
    var hit = mine.filter(function (p) { return plain(p.icon) === exact; })[0]
      || mine.filter(function (p) { return bare(p.short) === want || bare(p.name) === want || bare(p.icon.split("/")[1]) === want; })[0]
      || (want.length >= 2 ? mine.filter(function (p) { return initials(p) === want; })[0] : null);
    return hit ? hit.icon : general[word] ? word : "";
  }

  /* The mark of each name of a text, by name, "" for none. `list` is
   * `[{name, asked, within}]`, `asked` what its `[icon: ...]` says and
   * `within` the frames it sits in, the nearest first; `frames` the names of
   * all its frames, which often say whose cloud it is; `products` and `words`
   * what the app ships (`/api/canvas/parts`); `general` the plain icons. */
  function marksFor(list, frames, products, words, general) {
    general = Object.assign(bag(), general);
    var index = indexed(products, words), out = bag(), homes = bag(), framed = bag();
    list.forEach(function (one) {
      if (one.asked) {
        out[one.name] = askedFor(products, general, one.asked);
        if (SETS.indexOf(setOf(out[one.name])) !== -1) homes[setOf(out[one.name])] = true;
        return;
      }
      var whose = providerSaid(one.name);
      if (whose) { homes[whose.set] = true; return; }
      // Azure runs a Redis and a PostgreSQL, which makes neither Azure's.
      if (branded(index, one.name, general)) return;
      var sure = ofProviders(index, one.name, "sure");
      if (sure.length === 1) homes[sure[0]] = true;
    });
    (frames || []).forEach(function (f) { var whose = providerSaid(f); if (whose) framed[whose.set] = true; });
    // A frame named for a provider settles whose diagram it is. With none, it
    // is the one provider all that is on it agrees on, a name with a prefix no
    // more than a product: an AWS system that signs people in through Azure AD
    // is not Azure's. Where frames name two, a box is its nearest frame's.
    var from = Object.keys(framed).length ? framed : homes;
    var home = Object.keys(from).length === 1 ? Object.keys(from)[0] : "";
    list.forEach(function (one) {
      if (one.asked) return;
      var near = (one.within || []).map(providerSaid).filter(Boolean)[0];
      out[one.name] = markOf(one.name, near ? near.set : home, index, general);
    });
    return out;
  }

  function markOf(name, home, index, general) {
    var told = providerSaid(name);
    if (told) {
      // As it is titled, then without the provider's name: `Azure SQL`.
      var theirs = provided(index, told.set, name) || provided(index, told.set, told.rest);
      if (theirs) return theirs.icon;
      name = told.rest || name;
      home = told.set;
    }
    var word = said(name), usual = COMMON[word];
    if (usual) {
      // The provider's for the kind of thing it is, else its own of that name.
      var its = home && usual.kind && (bared(index.kinds[home][usual.kind]) || (provided(index, home, name) || {}).icon);
      if (its) return its;
      // A plain icon, or for an API gateway the mark it is known by: that one
      // is a provider's, so only where the diagram is nobody's.
      return general[usual.icon] || (!home && usual.icon.indexOf("/") !== -1) ? usual.icon : "";
    }
    if (home) {
      var own = provided(index, home, name);
      if (own) return own.icon;
    }
    var brand = branded(index, name, general);
    if (brand) return brand;
    // Another provider's product beside this one's, by a name that is only
    // that; and with no provider to go by, by one that is enough alone.
    var others = ofProviders(index, name, home ? "sure" : "alone");
    if (others.length === 1 || (others.length && !home)) return provided(index, others[0], name).icon;
    // Else a plain icon of the name: Lock, Terminal; not a letter's, X's.
    return slug(name).length > 2 && general[slug(name)] ? slug(name) : "";
  }

  // A mark as a shape names it, `aws/s3`, of the file `map.json` says.
  function bared(icon) { return String(icon || "").replace(/\.svg$/, ""); }

  window.TerraneMarks = { marksFor: marksFor };
})();
