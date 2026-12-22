import configparser
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from radiant_fulcrum_workflow import workflow as wf_mod


class TestWorkflow12Fixes(unittest.TestCase):
    def test_setup_cfg_requires_wheely_radiant_1_1_or_newer(self):
        cfg = configparser.ConfigParser()
        cfg.read(Path(__file__).parents[1] / "setup.cfg")
        req = cfg["options"]["install_requires"]
        self.assertIn("wheely-radiant>=1.1.0,<2.0.0", req)

    def test_default_profiles_preserve_raw_intensity(self):
        with tempfile.TemporaryDirectory() as td:
            p_lf = wf_mod._to_libfree_params(
                library="lib.tsv",
                fasta="db.fasta",
                mzml=["a.mzML"],
                fdr_thresh=None,
                config="c.radiantConfig",
                results_dir=td,
            )
            p_mbr = wf_mod._to_mbr_params(
                library="lib.tsv",
                fasta="db.fasta",
                mzml=["a.mzML"],
                fdr_thresh=None,
                config="c.radiantConfig",
                results_dir=td,
            )
        self.assertEqual(p_lf.peptide_quant.intensity_column, "radiant_intensity")
        self.assertEqual(p_mbr.peptide_quant.intensity_column, "radiant_intensity")
        self.assertEqual(p_lf.peptide_quant.qvalue_threshold, 0.01)
        self.assertEqual(p_mbr.peptide_quant.qvalue_threshold, 0.01)

    def test_fdr_thresh_propagates_to_peptide_quant(self):
        with tempfile.TemporaryDirectory() as td:
            p_lf = wf_mod._to_libfree_params(
                library="lib.tsv",
                fasta="db.fasta",
                mzml=["a.mzML"],
                fdr_thresh=0.05,
                config="c.radiantConfig",
                results_dir=td,
            )
            p_mbr = wf_mod._to_mbr_params(
                library="lib.tsv",
                fasta="db.fasta",
                mzml=["a.mzML"],
                fdr_thresh=0.05,
                config="c.radiantConfig",
                results_dir=td,
            )
        self.assertEqual(p_lf.peptide_quant.qvalue_threshold, 0.05)
        self.assertEqual(p_mbr.peptide_quant.qvalue_threshold, 0.05)

    def test_overriding_backend_to_basic_rebuilds_options(self):
        captured = {}

        def _fake_wf(**kwargs):
            captured.update(kwargs)
            return ("psms", "prots")

        with tempfile.TemporaryDirectory() as td, patch.object(
            wf_mod, "_get_workflow", return_value=_fake_wf
        ):
            wf_mod.radiant(
                library="lib.tsv",
                fasta="db.fasta",
                mzml=["a.mzML"],
                results_dir=td,
                overrides={"peptide_quant": {"backend": "basic"}},
            )
        pq = captured["peptide_quant"]
        self.assertEqual(pq["backend"], "basic")
        self.assertEqual(pq["intensity_column"], "TotalIntensityRaw")
        for bad_key in (
            "fragment_score_threshold",
            "max_transitions",
            "min_transitions",
            "fallback_to_raw",
            "qvalue_threshold",
        ):
            self.assertNotIn(bad_key, pq)
        self.assertEqual(pq["normalization"]["backend"], "mediandense")


if __name__ == "__main__":
    unittest.main()
