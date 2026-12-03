import io
import unittest

import pandas as pd

from app.data_loader import SOURCE_COLUMNS, load_wildfire_source_data
from app.data_update import (
    build_data_update_report,
    build_wildfire_csv_download,
    process_wildfire_data_update,
    read_uploaded_wildfire_csv,
)


class DataUpdateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.current = load_wildfire_source_data()

    def _new_row(self) -> pd.DataFrame:
        row = self.current.iloc[[0]].copy()
        row.loc[:, "발생일시_년"] = "2026"
        row.loc[:, "진화종료시간_년"] = "2026"
        return row

    @staticmethod
    def _csv_bytes(df: pd.DataFrame, encoding: str = "utf-8-sig") -> bytes:
        return df.to_csv(index=False).encode(encoding)

    def test_reads_utf8_sig_and_cp949_with_source_schema(self) -> None:
        sample = self._new_row()

        for encoding in ("utf-8-sig", "cp949"):
            with self.subTest(encoding=encoding):
                loaded = read_uploaded_wildfire_csv(self._csv_bytes(sample, encoding))
                self.assertEqual(tuple(loaded.columns), SOURCE_COLUMNS)
                self.assertEqual(len(loaded), 1)

    def test_append_excludes_exact_duplicates_and_preserves_existing_rows(self) -> None:
        existing_row = self.current.iloc[[0]]
        new_row = self._new_row()
        upload = pd.concat([existing_row, new_row, new_row], ignore_index=True)
        original_current = self.current.copy(deep=True)

        result = process_wildfire_data_update(
            self.current,
            self._csv_bytes(upload),
            "append",
        )

        self.assertEqual(result.uploaded_rows, 3)
        self.assertEqual(result.duplicate_rows_removed, 2)
        self.assertEqual(len(result.source_dataframe), len(self.current) + 1)
        pd.testing.assert_frame_equal(self.current, original_current)
        self.assertEqual(len(result.cleaned_dataframe), len(result.source_dataframe))

    def test_replace_uses_upload_only_and_deduplicates_file_rows(self) -> None:
        new_row = self._new_row()
        upload = pd.concat([new_row, new_row], ignore_index=True)

        result = process_wildfire_data_update(
            self.current,
            self._csv_bytes(upload),
            "replace",
        )

        self.assertEqual(result.previous_rows, len(self.current))
        self.assertEqual(result.duplicate_rows_removed, 1)
        self.assertEqual(len(result.source_dataframe), 1)
        self.assertEqual(result.source_dataframe.iloc[0]["발생일시_년"], "2026")

    def test_rejects_mismatched_schema_and_invalid_values(self) -> None:
        sample = self._new_row()
        missing_column_csv = self._csv_bytes(sample.drop(columns=["발생원인_기타"]))
        with self.assertRaisesRegex(ValueError, "동일한 18개 컬럼"):
            read_uploaded_wildfire_csv(missing_column_csv)

        extra_column_csv = self._csv_bytes(sample.assign(추가컬럼="unexpected"))
        with self.assertRaisesRegex(ValueError, "추가 컬럼"):
            read_uploaded_wildfire_csv(extra_column_csv)

        invalid_date = sample.copy()
        invalid_date.loc[:, "발생일시_월"] = "13"
        with self.assertRaisesRegex(ValueError, "발생일시"):
            read_uploaded_wildfire_csv(self._csv_bytes(invalid_date))

        invalid_area = sample.copy()
        invalid_area.loc[:, "피해면적_합계"] = "not-a-number"
        with self.assertRaisesRegex(ValueError, "피해면적_합계"):
            read_uploaded_wildfire_csv(self._csv_bytes(invalid_area))

    def test_downloads_final_csv_and_report(self) -> None:
        result = process_wildfire_data_update(
            self.current,
            self._csv_bytes(self._new_row()),
            "replace",
        )
        csv_payload = build_wildfire_csv_download(result)
        downloaded = pd.read_csv(
            io.BytesIO(csv_payload),
            encoding="utf-8-sig",
            dtype=str,
        )
        report = build_data_update_report(result, "annual-update.csv")

        self.assertEqual(tuple(downloaded.columns), SOURCE_COLUMNS)
        self.assertEqual(len(downloaded), 1)
        self.assertIn("전체 갱신본 교체", report)
        self.assertIn("최종 통합 행 수: 1건", report)
        self.assertIn("2026–2026년", report)


if __name__ == "__main__":
    unittest.main()
