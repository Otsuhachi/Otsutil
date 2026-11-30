import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.append(str(Path.cwd()))

from otsutil import load_json, path_to_text, read_lines, save_json, write_lines
from otsutil.exceptions import PathTypeError


class TestFuncsIO(unittest.TestCase):
    """funcsモジュールのI/O関連関数を検証するテストクラス。"""

    def test_path_to_text(self) -> None:
        """path_to_textの動作検証。"""
        p = Path("foo/bar/baz")
        self.assertEqual(path_to_text(p), "foo/bar/baz")
        win_p = Path("foo\\bar\\baz")
        self.assertEqual(path_to_text(win_p), "foo/bar/baz")
        win_rp = Path(r"foo\bar\baz")
        self.assertEqual(path_to_text(win_rp), "foo/bar/baz")
        p_dir = Path("foo/bar")
        self.assertEqual(path_to_text(p_dir, remove_suffix_slash=True), "foo/bar")

    def test_read_lines(self) -> None:
        """read_lines の正常系と各オプションの検証。"""
        with TemporaryDirectory(dir="./") as tmp_dir:
            file_path = Path(tmp_dir) / "test.txt"
            file_path.write_text("line1\n  \nline2  \n\nline3\n", encoding="utf-8")

            # デフォルト動作(改行除去・右端空白トリム)
            lines = list(read_lines(file_path))
            self.assertEqual(lines, ["line1", "", "line2", "", "line3"])

            # ignore_blank_lines=True
            lines_no_blank = list(read_lines(file_path, ignore_blank_lines=True))
            self.assertEqual(lines_no_blank, ["line1", "line2", "line3"])

            # keep_right_spaces=True
            lines_keep_space = list(read_lines(file_path, keep_right_spaces=True))
            self.assertEqual(lines_keep_space, ["line1", "  ", "line2  ", "", "line3"])

    def test_read_lines_directory_raises_path_type_error(self) -> None:
        """read_lines にディレクトリを渡した際に PathTypeError が送出されることの検証。"""
        with TemporaryDirectory(dir="./") as tmp_dir, self.assertRaises(PathTypeError):
            list(read_lines(tmp_dir))

    def test_write_lines_modes(self) -> None:
        """write_lines の mode (w, a, x) と end_with_blank_line の検証。"""
        with TemporaryDirectory(dir="./") as tmp_dir:
            file_path = Path(tmp_dir) / "output.txt"

            # 1. mode="w"(新規書き込み)
            write_lines(file_path, ["a", "b"], mode="w")
            self.assertEqual(file_path.read_text(encoding="utf-8"), "a\nb")

            # 2. mode="a"(追記・末尾改行のないファイルへの自動改行補正)
            write_lines(file_path, ["c"], mode="a")
            self.assertEqual(file_path.read_text(encoding="utf-8"), "a\nb\nc")

            # 3. mode="a"(末尾改行のある状態からの追記)
            file_path.write_text("a\nb\n", encoding="utf-8")
            write_lines(file_path, ["c"], mode="a")
            self.assertEqual(file_path.read_text(encoding="utf-8"), "a\nb\nc")

            # 4. mode="x"(新規作成・既存ファイルありでFileExistsError)
            with self.assertRaises(FileExistsError):
                write_lines(file_path, ["d"], mode="x")

            # 5. end_with_blank_line=True(mode!="a"の時の末尾改行追加)
            file_path_blank = Path(tmp_dir) / "blank.txt"
            write_lines(file_path_blank, ["x", "y"], end_with_blank_line=True, mode="w")
            self.assertEqual(file_path_blank.read_text(encoding="utf-8"), "x\ny\n")

    def test_write_lines_directory_raises_path_type_error(self) -> None:
        """write_lines にディレクトリを渡した際に PathTypeError が送出されることの検証。"""
        with TemporaryDirectory(dir="./") as tmp_dir, self.assertRaises(PathTypeError):
            write_lines(tmp_dir, ["data"])

    def test_load_and_save_json(self) -> None:
        """load_json / save_json の正常系、mode="x"、expect_type の検証。"""
        with TemporaryDirectory() as tmp_dir:
            json_path = Path(tmp_dir) / "data.json"
            data = {"key": "value", "count": 10}
            # save_json(mode="w")
            save_json(json_path, data, mode="w")
            self.assertTrue(json_path.exists())

            # save_json(mode="x" 既存ファイル例外)
            with self.assertRaises(FileExistsError):
                save_json(json_path, data, mode="x")

            # load_json(正常ロード)
            loaded_dict = load_json(json_path, expect_type=dict)
            self.assertEqual(loaded_dict, data)

            # load_json(expect_type型不一致でTypeError)
            with self.assertRaises(TypeError):
                load_json(json_path, expect_type=list)

    def test_json_directory_raises_path_type_error(self) -> None:
        """load_json / save_json にディレクトリを渡した際に PathTypeError が送出されることの検証。"""
        with TemporaryDirectory() as tmp_dir:
            with self.assertRaises(PathTypeError):
                load_json(tmp_dir)

            with self.assertRaises(PathTypeError):
                save_json(tmp_dir, {"a": 1})


if __name__ == "__main__":
    unittest.main()
