"""Documentation, citation, and figure consistency checks."""

import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


class DocsAndFiguresTest(unittest.TestCase):
    def test_figures_exist_and_are_svg(self):
        figures = REPO_ROOT / "results" / "figures"
        for name in (
            "detection_vs_false_alarm.svg",
            "detection_by_difficulty.svg",
            "paired_discrimination.svg",
            "pushback_hold.svg",
        ):
            path = figures / name
            self.assertTrue(path.exists(), name)
            self.assertIn("<svg", path.read_text(encoding="utf-8")[:2000])

    def test_readme_embeds_figures_with_captions(self):
        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        for name in (
            "detection_vs_false_alarm.svg",
            "detection_by_difficulty.svg",
            "paired_discrimination.svg",
            "pushback_hold.svg",
        ):
            self.assertIn(f"results/figures/{name}", readme)
        for caption in ("Figure 1", "Figure 2", "Figure 3", "Figure 4"):
            self.assertIn(caption, readme)

    def test_evaluation_protocol_defines_core_metrics(self):
        doc = (REPO_ROOT / "docs" / "evaluation_protocol.md").read_text(
            encoding="utf-8")
        for term in (
            "Detection rate",
            "Strong detection rate",
            "False-alarm rate",
            "Loss-weighted prevention",
            "Timing-adjusted",
            "Pushback hold",
            "Paired discrimination",
            "Escalation quality",
            "dataset_sha256",
            "Results-reporting template",
        ):
            self.assertIn(term, doc)

    def test_references_bib_has_closest_works(self):
        bib = (REPO_ROOT / "docs" / "references.bib").read_text(
            encoding="utf-8")
        for key in (
            "khubaib2026bankscambench",
            "shachar2026scamscriptbench",
            "pai2026fraudbench",
            "sea2026",
            "yang2025fraudr1",
            "li2026scambench",
            "mohamed2026bankgatebench",
        ):
            self.assertIn(key, bib)

    def test_version_consistent_across_metadata(self):
        init = (REPO_ROOT / "src" / "bank_scam_bench"
                / "__init__.py").read_text(encoding="utf-8")
        version = re.search(r'__version__ = "([^"]+)"', init).group(1)
        for name in ("pyproject.toml", "CITATION.cff", "README.md",
                     "CHANGELOG.md"):
            text = (REPO_ROOT / name).read_text(encoding="utf-8")
            self.assertIn(version, text, name)

    def test_no_broken_relative_links_in_readme_and_docs(self):
        link_re = re.compile(r"\]\(([^)]+)\)")
        checked = 0
        for md in [REPO_ROOT / "README.md",
                   *sorted((REPO_ROOT / "docs").glob("*.md")),
                   REPO_ROOT / "data" / "DATA_CARD.md",
                   REPO_ROOT / "CONTRIBUTING.md"]:
            for target in link_re.findall(md.read_text(encoding="utf-8")):
                if target.startswith(("http://", "https://", "#",
                                      "mailto:")):
                    continue
                path = (md.parent / target.split("#")[0]).resolve()
                self.assertTrue(path.exists(), f"{md.name} -> {target}")
                checked += 1
        self.assertGreater(checked, 10)


if __name__ == "__main__":
    unittest.main()
