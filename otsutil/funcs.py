import fnmatch
import json
import logging
from collections import deque
from collections.abc import Collection, Iterable, Iterator, Sequence
from pathlib import Path
from typing import Any, Literal, Never, TypeGuard, overload

from .exceptions import PathTypeError
from .types import ExpectType, OptPath, OptStrPath, StrPath

"""よく使う関数を纏めたモジュール。"""

__all__ = [
    "deduplicate",
    "get_sub_paths",
    "is_all_type",
    "is_dict_key_type",
    "is_dict_type",
    "is_dict_value_type",
    "is_type",
    "iter_sub_paths",
    "load_json",
    "path_to_text",
    "read_lines",
    "same_path",
    "save_json",
    "setup_path",
    "str_to_path",
    "write_lines",
]


logger = logging.getLogger(__name__)


@overload
def deduplicate[T](values: frozenset[T]) -> frozenset[T]: ...  # type: ignore[overload-overlap]


@overload
def deduplicate[T](values: set[T]) -> set[T]: ...


@overload
def deduplicate[T](values: tuple[T, ...]) -> tuple[T, ...]: ...


@overload
def deduplicate[T](values: deque[T]) -> deque[T]: ...


@overload
def deduplicate(values: str) -> Never: ...


@overload
def deduplicate[T](values: Iterable[T]) -> list[T]: ...


def deduplicate[T](values: Iterable[T]) -> Iterable[T]:
    """Iterableから重複を取り除く。
    文字列は処理できない。

    `set(values)`と違い順番を保持する。
    一部の型は元の型を保持し、それ以外の型はlist[T]として返す。

    Args:
        values (Iterable[T]): 重複を取り除きたいIterable。

    Raises:
        TypeError: 文字列が渡された場合。

    Returns:
        Iterable[T]: 重複を除去したIterable。
    """
    if isinstance(values, str):
        msg = "文字列から重複を取り除くことはできません。"
        logger.error(msg)
        raise TypeError(msg)

    res = list(dict.fromkeys(values))

    if isinstance(values, frozenset):
        return frozenset(res)
    if isinstance(values, set):
        return set(res)
    if isinstance(values, tuple):
        return tuple(res)
    if isinstance(values, deque):
        return deque(res)

    return res


def get_sub_paths(
    root: StrPath,
    *,
    recursive: bool = True,
    include_exts: Iterable[str] | None = None,
    include_names: Iterable[str] | None = None,
    exclude_names: Iterable[str] | None = None,
    only_file: bool = False,
    only_dir: bool = False,
) -> list[Path]:
    """ディレクトリ内の子パスをフィルタリングして一括取得する。

    Args:
        root (StrPath): 探索先のルートディレクトリ。
        recursive (bool, optional): 再帰的に探索するか。 Defaults to True.
        include_exts (Iterable[str] | None, optional): 抽出する拡張子のリスト。 Defaults to None.
        include_names (Iterable[str] | None, optional): 抽出する名前のパターン（ワイルドカード可）。 Defaults to None.
        exclude_names (Iterable[str] | None, optional): 除外する名前のパターン（ワイルドカード可）。 Defaults to None.
        only_file (bool, optional): ファイルのみを抽出するか。 Defaults to False.
        only_dir (bool, optional): ディレクトリのみを抽出するか。 Defaults to False.

    Raises:
        ValueError: `only_file`, `only_dir`を両方Trueにした場合。
        PathTypeError: `root.is_dir()`がFalseの場合。

    Returns:
        list[Path]: 抽出したパス。
    """
    return list(
        iter_sub_paths(
            root=root,
            recursive=recursive,
            include_exts=include_exts,
            include_names=include_names,
            exclude_names=exclude_names,
            only_file=only_file,
            only_dir=only_dir,
        )
    )


@overload
def is_all_type[T](itr: deque[Any], expect_type: ExpectType[T], use_isinstance: bool = True) -> TypeGuard[deque[T]]: ...


@overload
def is_all_type[T](itr: list[Any], expect_type: ExpectType[T], use_isinstance: bool = True) -> TypeGuard[list[T]]: ...


@overload
def is_all_type[T](itr: set[Any], expect_type: ExpectType[T], use_isinstance: bool = True) -> TypeGuard[set[T]]: ...


@overload
def is_all_type[T](itr: tuple[Any, ...], expect_type: ExpectType[T], use_isinstance: bool = True) -> TypeGuard[tuple[T, ...]]: ...


@overload
def is_all_type[T](itr: frozenset[Any], expect_type: ExpectType[T], use_isinstance: bool = True) -> TypeGuard[frozenset[T]]: ...


@overload
def is_all_type[T](itr: Sequence[Any], expect_type: ExpectType[T], use_isinstance: bool = True) -> TypeGuard[Sequence[T]]: ...


@overload
def is_all_type[T](itr: Collection[Any], expect_type: ExpectType[T], use_isinstance: bool = True) -> TypeGuard[Collection[T]]: ...


def is_all_type[T](
    itr: Collection[Any],
    expect_type: ExpectType[T],
    use_isinstance: bool = True,
) -> TypeGuard[Collection[T]]:
    """渡されたCollectionオブジェクトの中身が全て`expect_type型`であるか判定する。

    Args:
        itr (Collection[Any]): 判定対象。
        expect_type (ExpectType[T]): 対象型。
        use_isinstance (bool, optional): isinstanceを使って判定するか。 Defaults to True.

    Returns:
        TypeGuard[Collection[T]]: 判定結果。
    """
    return all(
        is_type(
            x,
            expect_type,
            use_isinstance=use_isinstance,
        )
        for x in itr
    )


def is_dict_key_type[K_in, K, V](
    dic: dict[K_in, V],
    expect_type: ExpectType[K],
    use_isinstance: bool = True,
) -> TypeGuard[dict[K, V]]:
    """辞書のキーが全て`K型`であるか検証する。

    Args:
        dic (dict[K_in, V]): 対象の辞書。
        expect_type (ExpectType[K]): 対象型。
        use_isinstance (bool): isinstanceを使って判定するか。 defaults to True.

    Returns:
        TypeGuard[dict[K, V]]: 判定結果。
    """
    return is_all_type(
        dic.keys(),
        expect_type=expect_type,
        use_isinstance=use_isinstance,
    )


def is_dict_type[K_in, V_in, K, V](
    dic: object | dict[K_in, V_in],
    expect_type_key: ExpectType[K],
    expect_type_value: ExpectType[V],
    use_isinstance_key: bool = True,
    use_isinstance_value: bool = True,
) -> TypeGuard[dict[K, V]]:
    """辞書型かつ、辞書のキーが全て`K型`かつ、値が全て`V型`であるか検証する。

    Args:
        dic (dict[K_in, V_in]): 対象のオブジェクト。
        expect_type_key (ExpectType[K]): キーの対象型。
        expect_type_value (ExpectType[V]): 値の対象型。
        use_isinstance_key (bool): キーの検証をisinstanceで行うか。 defaults to True.
        use_isinstance_value (bool): 値の検証をisinstanceで行うか。 defaults to True.

    Returns:
        TypeGuard[dict[K, V]]: 判定結果。
    """
    return (
        isinstance(dic, dict)
        and is_dict_key_type(
            dic,
            expect_type=expect_type_key,
            use_isinstance=use_isinstance_key,
        )
        and is_dict_value_type(
            dic,
            expect_type=expect_type_value,
            use_isinstance=use_isinstance_value,
        )
    )


def is_dict_value_type[V_in, K, V](
    dic: dict[K, V_in],
    expect_type: ExpectType[V],
    use_isinstance: bool = True,
) -> TypeGuard[dict[K, V]]:
    """辞書の値が全て`V型`であるか検証する。

    Args:
        dic (dict[K, V_in]): 対象の辞書。
        expect_type (ExpectType[V]): 対象型。
        use_isinstance (bool): isinstanceを使って判定するか。 defaults to True.

    Returns:
        TypeGuard[dict[K, V]]: 判定結果。
    """
    return is_all_type(
        dic.values(),
        expect_type=expect_type,
        use_isinstance=use_isinstance,
    )


def is_type[T](
    obj: Any,
    expect_type: ExpectType[T],
    use_isinstance: bool = True,
) -> TypeGuard[T]:
    """渡されたオブジェクトが`expect_type型`であるか判定する。

    Args:
        obj (Any): 判定対象。
        expect_type (ExpectType[T]): 対象型。
        use_isinstance (bool, optional): isinstanceを使って判定するか。 Defaults to True.

    Returns:
        TypeGuard[T]: 判定結果。
    """
    actual_type = type(None) if expect_type is None else expect_type
    if use_isinstance:
        return isinstance(obj, actual_type)
    return type(obj) in actual_type if isinstance(actual_type, tuple) else type(obj) is actual_type


def iter_sub_paths(
    root: StrPath,
    *,
    recursive: bool = True,
    include_exts: Iterable[str] | None = None,
    include_names: Iterable[str] | None = None,
    exclude_names: Iterable[str] | None = None,
    only_file: bool = False,
    only_dir: bool = False,
) -> Iterator[Path]:
    """ディレクトリ内の子パスをフィルタリングして順次取得する。

    Args:
        root (StrPath): 探索先のルートディレクトリ。
        recursive (bool, optional): 再帰的に探索するか。 Defaults to True.
        include_exts (Iterable[str] | None, optional): 抽出する拡張子のリスト。 Defaults to None.
        include_names (Iterable[str] | None, optional): 抽出する名前のパターン（ワイルドカード可）。 Defaults to None.
        exclude_names (Iterable[str] | None, optional): 除外する名前のパターン（ワイルドカード可）。 Defaults to None.
        only_file (bool, optional): ファイルのみを抽出するか。 Defaults to False.
        only_dir (bool, optional): ディレクトリのみを抽出するか。 Defaults to False.

    Raises:
        ValueError: `only_file`, `only_dir`を両方Trueにした場合。
        PathTypeError: `root.is_dir()`がFalseの場合。

    Yields:
        Iterator[Path]: 抽出したパス。
    """
    if only_file and only_dir:
        msg = "`only_file`と`only_dir`は同時に`True`に指定できません。"
        logger.error(msg)
        raise ValueError(msg)

    root_path = str_to_path(root)
    if not root_path.is_dir():
        status = "ディレクトリではありません" if root_path.exists() else "存在しません"
        logger.error(f"`{root_path}`は{status}。")
        raise PathTypeError(f"指定されたパスは{status}。")

    def _normalize_itr(val: str | Iterable[str] | None) -> list[str]:
        if val is None:
            return []
        return [val] if isinstance(val, str) else list(val)

    i_names = {pat for pat in _normalize_itr(include_names) if pat}
    if include_exts:
        for ext in _normalize_itr(include_exts):
            clean_ext = ext.removeprefix("*").removeprefix(".")
            if clean_ext:
                i_names.add(f"*.{clean_ext}")
    e_names = {pat for pat in _normalize_itr(exclude_names) if pat}

    def _is_match(path: Path, patterns: set[str]) -> bool:
        """パス名または相対パスが指定されたパターンのいずれかにマッチするか判定する。"""
        name = path.name
        rel_path = str(path.relative_to(root_path))
        return any(fnmatch.fnmatch(name, pat) or fnmatch.fnmatch(rel_path, pat) or path.match(pat) for pat in patterns)

    def _should_include(path: Path) -> bool:
        if i_names and not _is_match(path, i_names):
            return False

        return not (e_names and _is_match(path, e_names))

    if not recursive:
        for p in root_path.iterdir():
            if only_file and not p.is_file():
                continue
            if only_dir and not p.is_dir():
                continue

            if _should_include(p):
                yield p

        return

    for dirpath, dirnames, filenames in root_path.walk():
        if e_names:
            dirnames[:] = [d for d in dirnames if not _is_match(dirpath / d, e_names)]

        if not only_dir:
            for fn in filenames:
                fp = dirpath / fn
                if _should_include(fp):
                    yield fp

        if not only_file:
            for dn in dirnames:
                dp = dirpath / dn
                if _should_include(dp):
                    yield dp


@overload
def load_json[T](
    file: StrPath,
    encoding: str = "utf-8",
    expect_type: ExpectType[T] = (dict, list),
    **kwargs,
) -> T: ...


@overload
def load_json(
    file: StrPath,
    encoding: str = "utf-8",
    expect_type: None = None,
    **kwargs,
) -> Any: ...


@overload
def load_json[T](
    file: StrPath,
    encoding: str = "utf-8",
    expect_type: ExpectType[T] | None = None,
    **kwargs,
) -> T | Any: ...


def load_json[T](
    file: StrPath,
    encoding: str = "utf-8",
    expect_type: ExpectType[T] | None = None,
    **kwargs,
) -> T | Any:
    """JSON形式のファイルを読み込む。

    Args:
        file (StrPath): 読み込むJSONファイル。
        encoding (str, optional): ファイルのエンコーディング。 Defaults to "utf-8".
        expect_type (ExpectType[T] | None, optional): 期待する型。 Defaults to None.

    Raises:
        PathTypeError: `file`がディレクトリの場合。
        FileNotFoundError: `file`が存在しない場合。
        TypeError: isinstance(data, `expect_type`)が`False`になる場合。

    Returns:
        T | Any: expect_type型と一致するjsonデータ。またはjsonデータ。
    """
    path = str_to_path(file)
    _ensure_file_path(path)

    with path.open("r", encoding=encoding) as f:
        load_kwargs = {k: v for k, v in kwargs.items() if k != "fp"}
        load_kwargs["fp"] = f
        data = json.load(**load_kwargs)
    if expect_type is not None and not isinstance(data, expect_type):
        logger.error(f"`{path}`のデータは期待する型と一致しません（期待する型: {expect_type}, type: {type(data)}）。")
        raise TypeError(f"読み込んだデータは期待する型と一致しません（期待する型: {expect_type}, type: {type(data)}）。")

    return data


def path_to_text(
    path: Path,
    *,
    remove_suffix_slash: bool = False,
) -> str:
    """パスを文字列に変換します。

    str(path)と違い`\\`ではなく`/`をパスの区切りにします。

    Args:
        path (Path): 文字列化したいパス。
        remove_suffix_slash (bool, optional): 文字列末尾の`/`を取り除くか。 Defaults to False.

    Returns:
        str: パス文字列。
    """
    res = str(path).replace("\\", "/")
    if remove_suffix_slash:
        res = res.removesuffix("/")
    return res


def read_lines(
    file: StrPath,
    *,
    ignore_blank_lines: bool = False,
    keep_right_spaces: bool = False,
    blank_on_whitespace: bool = True,
    encoding: str = "utf-8",
    **kwargs: Any,
) -> Iterator[str]:
    """ファイルを読み込み、1行ずつ返すイテレータを生成する。

    Args:
        file (StrPath): 読み込むファイルのパス。
        ignore_blank_lines (bool, optional): 空白行(`str.strip`して空になる行)を無視するか。 Defaults to False.
        keep_right_spaces (bool, optional): 右端空白文字を残すか。 Defaults to False.
        blank_on_whitespace (bool, optional): 空白文字のみの行も空行とみなすか(`ignore_blank_lines=True`時)。 Defaults to True.
        encoding (str, optional): ファイルのエンコーディング。 Defaults to "utf-8".
        **kwargs (Any): `Path.open`に渡される追加のキーワード引数。`mode`は`r`固定です。

    Raises:
        PathTypeError: `file`がファイル以外の場合。
        FileNotFoundError: `file`が存在しない場合。

    Yields:
        Iterator[str]: 各行。
    """

    def normalize_line_end(text: str) -> str:
        text = text.removesuffix("\r\n").removesuffix("\n")
        return text if keep_right_spaces else text.rstrip()

    def keep_line(text: str) -> bool:
        target = text.strip() if blank_on_whitespace else text
        return bool(target)

    path = str_to_path(file)
    _ensure_file_path(path)

    open_kwargs = {k: v for k, v in kwargs.items() if k not in ("encoding", "file", "mode")}
    open_kwargs["encoding"] = encoding

    with path.open("r", **open_kwargs) as f:
        gen = (normalize_line_end(x) for x in f)
        if ignore_blank_lines:
            gen = filter(keep_line, gen)
        yield from gen


def same_path(
    *paths: StrPath,
    allow_missing: bool = True,
) -> bool:
    """`paths`が実体として同一か判定する。

    Args:
        *paths (StrPath): 比較するパス群。
        allow_missing (bool, optional): `paths`の要素数が2未満の場合を許容するか。 Defaults to True.

    Returns:
        bool: 判定結果。
    """
    if (length := len(paths)) < 2:
        if allow_missing:
            return True
        msg = f"pathsの要素数が2未満です（要素数: {length}）。"
        logger.error(msg)
        raise ValueError(msg)

    p1, *items = (str_to_path(p, resolve=True) for p in paths)

    return all(p1 == path for path in items)


def save_json(
    file: StrPath,
    data: Any,
    encoding: str = "utf-8",
    indent: int | str | None = 4,
    *,
    ensure_ascii: bool = False,
    sort_keys: bool = True,
    mode: Literal["w", "x"] = "w",
    **kwargs,
) -> None:
    """指定したファイルにデータをJSON形式で書き出す。

    Args:
        file (StrPath): 出力先のファイルパス。
        data (Any): 書き出すデータ。
        encoding (str, optional): ファイルのエンコーディング。 Defaults to "utf-8".
        indent (int | str | None, optional): json.dump の indent 引数。 Defaults to 4.
        ensure_ascii (bool, optional): json.dump の ensure_ascii 引数。 Defaults to False.
        sort_keys (bool, optional): json.dump の sort_keys 引数。 Defaults to True.
        mode (Literal["w", "x"], optional): 書き込みモード。 Defaults to "w".
        **kwargs (Any): json.dump に渡される追加のキーワード引数。

    mode:
        w: 新規または上書き。
        x: 新規限定。

    Raises:
        PathTypeError: `file`がディレクトリの場合。
        FileExistsError: `mode="x"`かつ`file`が存在している場合。
    """
    path = setup_path(file)
    _ensure_file_path(path)

    with path.open(mode=mode, encoding=encoding) as f:
        dump_kwargs = {k: v for k, v in kwargs.items() if k not in ("fp", "obj", "ensure_ascii", "indent", "sort_keys")}
        dump_kwargs["fp"] = f
        dump_kwargs["obj"] = data
        dump_kwargs["ensure_ascii"] = ensure_ascii
        dump_kwargs["indent"] = indent
        dump_kwargs["sort_keys"] = sort_keys
        json.dump(**dump_kwargs)


@overload
def setup_path(
    path: StrPath,
    *,
    is_dir: bool = False,
    resolve: bool | Literal["strict"] = False,
) -> Path: ...


@overload
def setup_path(
    path: OptPath,
    *,
    is_dir: bool = False,
    resolve: bool | Literal["strict"] = False,
) -> OptPath: ...


@overload
def setup_path(
    path: OptStrPath,
    *,
    is_dir: bool = False,
    resolve: bool | Literal["strict"] = False,
) -> OptPath: ...


def setup_path(
    path: OptStrPath,
    *,
    is_dir: bool = False,
    resolve: bool | Literal["strict"] = False,
) -> OptPath:
    """親ディレクトリの存在を保証し、Pathオブジェクトを返します。Noneを渡した場合はNoneを返す。

    Args:
        path (OptStrPath): セットアップしたいパス。
        is_dir (bool, optional): 指定したパス自体をディレクトリとして作成するか。 Defaults to False.
        resolve (bool | Literal["strict"], optional): `Path.resolve`をするか。 Defaults to False.

    Returns:
        OptPath: セットアップされたパス。
    """
    p = str_to_path(path=path, resolve=resolve)
    if p is None:
        return p

    target = p if is_dir else p.parent
    if not target.exists():
        target.mkdir(parents=True)

    return p


@overload
def str_to_path(
    path: StrPath,
    *,
    resolve: bool | Literal["strict"] = False,
) -> Path: ...


@overload
def str_to_path(
    path: OptPath,
    *,
    resolve: bool | Literal["strict"] = False,
) -> OptPath: ...


@overload
def str_to_path(
    path: OptStrPath,
    *,
    resolve: bool | Literal["strict"] = False,
) -> OptPath: ...


def str_to_path(
    path: OptStrPath,
    *,
    resolve: bool | Literal["strict"] = False,
) -> OptPath:
    """パスを取得する。Noneを渡した場合はNoneを返す。

    Args:
        path (OptStrPath): パス。
        resolve (bool | Literal["strict"], optional): `Path.resolve`をするか。 Defaults to False.

    Returns:
        OptPath: パスまたはNone。
    """
    if path is None:
        return path
    if not isinstance(path, Path):
        path = Path(path)
    if resolve is False:
        return path
    return path.resolve(strict=True) if resolve == "strict" else path.resolve()


def write_lines(
    file: StrPath,
    lines: Iterable[Any],
    *,
    end_with_blank_line: bool = False,
    encoding: str = "utf-8",
    mode: Literal["w", "a", "x"] = "w",
    **kwargs: Any,
) -> None:
    """ファイルにIterableの各要素を1行ずつ書き出す。

    Args:
        file (StrPath): 出力先のファイルパス。
        lines (Iterable[Any]): 書き出す内容。
        end_with_blank_line (bool, optional): ファイルの末尾を空白行で終わらせるか。 Defaults to False.
        encoding (str, optional): ファイルのエンコーディング。 Defaults to "utf-8".
        mode (Literal["w", "a", "x"], optional): 書き込みモード。 Defaults to "w".
        **kwargs (Any): `Path.open`に渡される追加のキーワード引数。

    mode:
        w: 新規または上書き。
        a: 新規または追記。
        x: 新規限定。

    Raises:
        PathTypeError: `file`がディレクトリの場合。
        FileExistsError: `mode="x"`かつ`file`が存在している場合。
    """
    path = setup_path(file)
    _ensure_file_path(path)
    open_kwargs = {k: v for k, v in kwargs.items() if k not in ("mode", "file")}
    open_kwargs["encoding"] = encoding

    needs_leading_newline = False
    if mode == "a" and path.exists() and path.stat().st_size > 0:
        with path.open(mode="rb") as rb_f:
            rb_f.seek(-1, 2)
            needs_leading_newline = rb_f.read(1) != b"\n"
    with path.open(mode=mode, **open_kwargs) as f:
        for i, line in enumerate(line_list := [x if isinstance(x, str) else str(x) for x in lines]):
            if i > 0 or (i == 0 and needs_leading_newline):
                f.write("\n")
            f.write(line)

        if mode != "a" and end_with_blank_line and (not line_list or line_list[-1]):
            f.write("\n")


def _ensure_file_path(path: Path) -> None:
    status = "ディレクトリとして存在しています" if path.is_dir() else "ファイルではありません" if (path.exists() and not path.is_file()) else None
    if status is not None:
        logger.error(f"`{path}`は{status}。")
        raise PathTypeError(f"指定されたパスは{status}。")
