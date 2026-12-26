"""The mark each name of a text carries (`canvas/marks.js`), from the words
and the marks the app really ships, run whole in a page with nothing else on
it."""

from __future__ import annotations

import json
import sys
import unittest

from _fixture import REPO

WEB = REPO / "80_APP" / "web"

#: Names a person types, each alone on its diagram, and the mark it finds.
ALONE = {
    "S3": "aws/s3", "EC2": "aws/ec2", "RDS": "aws/rds", "Lambda": "aws/lambda", "DynamoDB": "aws/dynamodb",
    "SQS": "aws/sqs", "SNS": "aws/sns", "CloudFront": "aws/cloudfront", "API Gateway": "aws/api-gateway",
    "ECS": "aws/ecs", "EKS": "aws/eks", "ElastiCache": "aws/elasticache", "Route 53": "aws/route53",
    "SES": "aws/amazon-simple-email-service", "ALB": "aws/elb", "S3 bucket": "aws/s3", "Amazon S3": "aws/s3",
    "Orders (RDS)": "aws/rds",
    "Postgres": "brands/postgresql", "PostgreSQL": "brands/postgresql", "MySQL": "brands/mysql",
    "Redis": "brands/redis", "Redis cache": "brands/redis", "Kafka": "brands/apachekafka",
    "MongoDB": "brands/mongodb", "Kubernetes": "brands/kubernetes",
    "Blob Storage": "azure/storage-account", "AKS": "azure/aks", "Cosmos DB": "azure/cosmos-db",
    "Azure Load Balancer": "azure/load-balancer",
    "Cloud Run": "gcp/cloud-run", "BigQuery": "gcp/bigquery", "GKE": "gcp/gke", "Pub/Sub": "gcp/pubsub",
}

#: What any provider has, by its plain name: on a diagram of nobody's, and on
#: one that is plainly one provider's.
PLAIN = {
    "Users": ("users", "users", "users", "users"),
    "Load Balancer": ("split", "aws/elb", "azure/load-balancer", "gcp/cat-networking"),
    "Database": ("database", "aws/rds", "azure/sql-database", "gcp/cloud-sql"),
    "Queue": ("list-ordered", "aws/sqs", "azure/service-bus", "gcp/cat-integration"),
    "Browser": ("app-window",) * 4,
    "Network": ("network",) * 4,
}
#: Names no mark is for. Azure titles one of its marks `A`, and X is a vendor.
NOBODYS = ("A", "X", "Orders", "Payments", "Orders database", "Billing service")


class TestTheMarkANameCarries(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        from terrane.draw.browser import Chrome, browser_path

        if not browser_path():
            raise unittest.SkipTest("no browser on this machine")
        sys.path.insert(0, str(REPO / "80_APP" / "app"))
        import importlib

        import server

        # Another file's tests may have left it reading a scratch estate.
        importlib.reload(server)
        server.REPO_ROOT = REPO
        parts = server.api_canvas_parts({}, {})
        cls.shipped = {p["icon"] for p in parts["products"]}
        cls.chrome = Chrome()
        cls.chrome.__enter__()
        cls.addClassCleanup(cls.chrome.__exit__, None, None, None)
        cls.page = cls.chrome.page("about:blank")
        cls.page.evaluate((WEB / "canvas" / "own-icons.js").read_text(encoding="utf-8") + "\n;0")
        cls.page.evaluate((WEB / "canvas" / "marks.js").read_text(encoding="utf-8") + "\n;0")
        cls.page.evaluate("window.P = %s; window.W = %s; 0" % (json.dumps(parts["products"]), json.dumps(parts["marks"])))

    def marks(self, *names, frames=(), asked=None, within=None) -> dict:
        """The marks of these names on one diagram; `asked` is name to icon,
        `within` name to the frames it sits in, the nearest first."""
        listed = [{"name": n, "asked": (asked or {}).get(n), "within": (within or {}).get(n, [])} for n in list(names) + list(asked or {})]
        got = self.page.evaluate("JSON.stringify(Object.assign({}, window.TerraneMarks.marksFor(%s, %s, P, W, "
                                 "window.TerraneOwnIcons)))" % (json.dumps(listed), json.dumps(list(frames))))
        return json.loads(got)

    def test_a_product_s_plain_name_finds_its_mark(self) -> None:
        for name, mark in ALONE.items():
            with self.subTest(name=name):
                self.assertEqual(self.marks(name)[name], mark)
                self.assertIn(mark, self.shipped)

    def test_what_any_provider_has_is_the_one_provider_s_or_nobody_s(self) -> None:
        for at, others in enumerate(((), ("Lambda", "DynamoDB"), ("Cosmos DB", "Key Vault"), ("BigQuery", "Cloud Run"))):
            got = self.marks(*(others + tuple(PLAIN)))
            for name, marks in PLAIN.items():
                with self.subTest(name=name, beside=others):
                    self.assertEqual(got[name], marks[at])

    def test_a_frame_or_an_icon_says_whose_diagram_it_is_too(self) -> None:
        self.assertEqual(self.marks("Load Balancer", frames=["AWS account"])["Load Balancer"], "aws/elb")
        self.assertEqual(self.marks("Load Balancer", asked={"Orders": "azure-aks"})["Load Balancer"],
                         "azure/load-balancer")

    def test_a_name_any_provider_has_never_unsettles_whose_diagram_it_is(self) -> None:
        # Each was "sure" by being in one provider's words, so an OpenAI box
        # on an AWS diagram made it nobody's.
        rows = (
            (["AWS account"], ("Lambda", "S3"), "aws", ("OpenAI", "Bastion", "Machine learning", "Virtual network",
                                                        "Container registry", "Resource group", "Subscription",
                                                        "API management", "Log analytics")),
            (["Azure"], ("AKS", "Cosmos DB"), "azure", ("VPN", "Private subnet", "Public subnet", "Internet gateway",
                                                        "Secrets manager", "API Gateway", "VPC", "IAM", "KMS",
                                                        "Transit gateway", "Certificate manager")),
            (["Google Cloud"], ("BigQuery", "Cloud Run"), "gcp", ("VPN", "Bastion", "IAM", "KMS", "API Gateway")))
        usual = {"aws": ("aws/elb", "aws/rds"), "azure": ("azure/load-balancer", "azure/sql-database"),
                 "gcp": ("gcp/cat-networking", "gcp/cloud-sql")}
        for frames, sure, home, names in rows:
            for name in names:
                # As the frame says it, and as its products do.
                for around in (frames, []):
                    with self.subTest(home=home, name=name, frames=around):
                        got = self.marks(*sure, "Load Balancer", "Database", name, frames=around)
                        self.assertEqual((got["Load Balancer"], got["Database"]), usual[home])
                        other = [s for s in usual if s != home]
                        self.assertNotIn(got[name].split("/")[0], other, got[name])

    def test_a_name_any_provider_has_says_no_provider(self) -> None:
        for name in ("OpenAI", "VPN", "Bastion", "Machine learning", "Virtual network", "Private subnet",
                     "Secrets manager", "Container registry", "API Gateway", "WAF", "NAT gateway", "Data pipeline",
                     "Directory service"):
            with self.subTest(name=name):
                got = self.marks(name, "Load Balancer", "Database", "Cache")
                self.assertEqual((got["Load Balancer"], got["Database"], got["Cache"]),
                                 ("split", "database", "database-zap"))

    def test_a_frame_settles_it_over_a_product_of_another_s(self) -> None:
        # The product keeps its own mark, being nobody else's.
        got = self.marks("Lambda", "Cosmos DB", "Load Balancer", frames=["AWS account"])
        self.assertEqual((got["Load Balancer"], got["Cosmos DB"]), ("aws/elb", "azure/cosmos-db"))

    def test_one_box_of_another_provider_s_does_not_take_the_diagram(self) -> None:
        # An AWS system that signs people in through Azure AD is ordinary.
        aws = ("Lambda", "S3", "Load Balancer", "Database")
        plain = ("split", "database")
        got = self.marks("Azure AD", *aws)
        self.assertEqual((got["Load Balancer"], got["Database"]), plain)
        self.assertEqual((got["Lambda"], got["S3"]), ("aws/lambda", "aws/s3"))
        got = self.marks(*aws, asked={"Orders": "azure-cosmos-db"})
        self.assertEqual((got["Load Balancer"], got["Database"], got["Orders"]), plain + ("azure/cosmos-db",))
        # A frame that names the provider does settle it.
        got = self.marks("Azure OpenAI", *aws, frames=["AWS account"])
        self.assertEqual((got["Load Balancer"], got["Database"], got["Azure OpenAI"]),
                         ("aws/elb", "aws/rds", "azure/openai"))
        # And said once, with nothing against it, a prefix or an icon is enough.
        self.assertEqual(self.marks("Azure Functions", "Load Balancer")["Load Balancer"], "azure/load-balancer")

    def test_with_frames_of_two_providers_a_box_is_its_nearest_frame_s(self) -> None:
        frames = ["AWS account", "VPC", "Azure subscription"]
        within = {"Load Balancer": ["VPC", "AWS account"], "Cache": ["Azure subscription"]}
        got = self.marks("Load Balancer", "Cache", "Database", "Lambda", frames=frames, within=within)
        # The database is in neither.
        self.assertEqual((got["Load Balancer"], got["Cache"], got["Database"]),
                         ("aws/elb", "azure/cache-redis", "database"))

    def test_an_everyday_word_is_no_vendor_s(self) -> None:
        for name in ("Tasks", "Task", "Make", "Discover", "Buffer", "Express", "Dash", "Canvas", "Render", "Target",
                     "Loop", "Relay", "Session", "Passport", "Ring", "Notes", "Progress", "Chase", "Event store",
                     "Contactless payment", "Change detection", "Data pipeline", "Service catalog"):
            with self.subTest(name=name):
                self.assertNotIn("/", self.marks(name)[name])
        for name in ("Stripe", "GitHub", "Docker", "Snowflake", "Grafana", "Apache Spark", "Notion", "Zoom", "Flutter"):
            with self.subTest(name=name):
                self.assertTrue(self.marks(name)[name].startswith("brands/"))

    def test_a_diagram_of_two_providers_gives_a_plain_name_to_neither(self) -> None:
        got = self.marks("Lambda", "Cosmos DB", "Load Balancer")
        self.assertEqual((got["Lambda"], got["Cosmos DB"], got["Load Balancer"]),
                         ("aws/lambda", "azure/cosmos-db", "split"))

    def test_what_a_vendor_makes_says_nothing_of_the_provider(self) -> None:
        # Azure's words hold Redis and PostgreSQL, which it runs and did not make.
        self.assertEqual(self.marks("Redis", "PostgreSQL", "Load Balancer")["Load Balancer"], "split")

    def test_a_name_that_is_no_product_s_has_no_mark(self) -> None:
        for beside in ("Lambda", "Cosmos DB"):
            for name in NOBODYS:
                with self.subTest(name=name, beside=beside):
                    self.assertEqual(self.marks(name, beside)[name], "")

    def test_a_name_every_object_has_is_a_name(self) -> None:
        self.assertEqual(self.marks("constructor", "toString", "Lambda"),
                         {"constructor": "", "toString": "", "Lambda": "aws/lambda"})

    def test_an_icon_asked_for_is_found_as_it_was(self) -> None:
        asked = {"a": "aws-ec2", "b": "aws-simple-storage-service", "c": "azure-cosmos-db", "d": "k8s-pod",
                 "e": "box", "f": "x", "g": "cisco-router", "h": "aws-ses", "i": "no-such-thing"}
        self.assertEqual(self.marks(asked=asked), {
            "a": "aws/ec2", "b": "aws/s3", "c": "azure/cosmos-db", "d": "brands/k8s-pod", "e": "box", "f": "x",
            "g": "brands/net-router", "h": "aws/amazon-simple-email-service", "i": ""})


if __name__ == "__main__":
    unittest.main()
