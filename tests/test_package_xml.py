"""Structure checks for src/package.xml (a pasted datasheet definition inside the transformer
broke the 1.0.4 builds on 21 Nov 2026: "Could not find attribute 'type'")."""
import os
import re
import xml.etree.ElementTree as ET

SRC = os.path.join(os.path.dirname(__file__), "..", "src")


def _root():
    return ET.parse(os.path.join(SRC, "package.xml")).getroot()


def test_package_header():
    p = _root()
    assert p.tag == "package"
    assert p.get("name") == "stsimseea"
    assert re.fullmatch(r"[1-9]\d*\.\d+\.\d+", p.get("version"))


def test_transformer_lists_datasheets_by_name_and_type_only():
    p = _root()
    defined = {ds.get("name") for ds in p.iter("dataSheet") if ds.get("type") is None}
    tr = p.find("transformer")
    assert tr is not None and tr.get("isRunnable") == "True"
    listed = [ds for ds in tr.iter("dataSheet")]
    assert listed, "transformer lists no datasheets"
    for ds in listed:
        assert set(ds.attrib) == {"name", "type"}, f"{ds.get('name')}: {ds.attrib}"
        assert ds.get("type") in ("Input", "Output")
        assert len(ds) == 0, f"{ds.get('name')}: full definition pasted inside the transformer"
        assert ds.get("name") in defined, f"{ds.get('name')} is not defined in the package"


def test_schema_update_for_current_minor_version():
    """A library made with an earlier minor version is updated by updates/update-<major.minor>.xml
    (SyncroSim.Core.XMLUpdateProvider). Without it the 1.1.0 library update failed with an SQL error."""
    import sqlite3
    p = _root()
    up = p.find("updateProvider")
    assert up is not None and up.get("className") == "SyncroSim.Core.XMLUpdateProvider"
    major, minor = p.get("version").split(".")[:2]
    if (major, minor) == ("1", "0"):
        return
    path = os.path.join(SRC, "updates", f"update-{major}.{minor}.xml")
    assert os.path.exists(path), path
    u = ET.parse(path).getroot()
    assert u.tag == "update"
    # every column of Options in package.xml exists after applying the update to a 1.0 table
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE stsimseea_Options (OptionsId INTEGER PRIMARY KEY, ScenarioId INTEGER, "
                "ReportByStratum INTEGER, Currency TEXT, MapOutput INTEGER)")
    for a in u.iter("action"):
        assert a.get("code") == "Exec" and a.get("condition") in ("TableExists", "TableNotExists")
        for item in a.iter("item"):
            con.execute(item.text)
    have = {r[1] for r in con.execute("PRAGMA table_info(stsimseea_Options)")}
    opts = next(ds for ds in p.iter("dataSheet") if ds.get("name") == "Options" and ds.get("type") is None)
    want = {c.get("name") for c in opts.iter("column")}
    assert want <= have, want - have
