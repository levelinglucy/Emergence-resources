import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
import correction as c

class Reload(unittest.TestCase):
    def test_separate_processes_and_controls(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d)/"new"
            def call(command,*args,ok=True):
                r=subprocess.run([sys.executable,"-B",str(Path(c.__file__).resolve()),
                                  command,str(folder),*args],text=True,capture_output=True)
                self.assertEqual(r.returncode==0,ok,r.stderr)
                return json.loads(r.stdout) if command=="retell" and ok else None
            call("init")
            original={b:call("retell",b) for b in c.BRANCHES}
            def correct(source=c.REFERENCE,before=c.CHANGE["before"],ok=True):
                call("correct","mirror-a","--source",source,"--before",before,"--after",c.CHANGE["after"],ok=ok)
            correct(source="an unrelated trip",ok=False)
            correct(before="a bronze tablet",ok=False)
            self.assertEqual(call("retell","mirror-a"),original["mirror-a"])
            correct()
            corrected=call("retell","mirror-a")
            self.assertEqual(corrected["revision"],1)
            self.assertEqual(corrected["facts"],dict(original["mirror-a"]["facts"],souvenir=c.CHANGE["after"]))
            self.assertIn("a clay compass",corrected["retelling"])
            self.assertNotIn("wooden",corrected["retelling"])
            self.assertEqual(call("retell","mirror-b"),original["mirror-b"])
            correct(ok=False)
            self.assertEqual(call("retell","mirror-a"),corrected)
            event=folder/"mirror-a.correction.json"
            (folder/"mirror-b.correction.json").write_bytes(event.read_bytes())
            call("retell","mirror-b",ok=False)
            self.assertEqual(call("retell","mirror-a"),corrected)

if __name__=="__main__":unittest.main()
