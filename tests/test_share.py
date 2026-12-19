"""Exercise the actual client-only sharing format and the public viewer."""

import json
import shutil
import subprocess
import unittest
from pathlib import Path

from hosting.build import build
from yearbook.book import SOURCES, Book, Usage
from yearbook.demo import sample
from yearbook.render import read

ROOT = Path(__file__).resolve().parents[1]


class ViewerTests(unittest.TestCase):
    def test_template_never_interpolates_raw_aggregates(self):
        page = build()
        self.assertIn('id="featured">null<', page)
        self.assertNotIn("2026-03-23", page)
        self.assertNotIn("script src=", page)
        self.assertIn('name="referrer" content="no-referrer"', page)
        for value in ("</script>", "https://example.org", "Y1" + ("1" * 1201)):
            with self.assertRaises(ValueError):
                build(value)


@unittest.skipUnless(shutil.which("node"), "Node required for the JS codec")
class SharingTests(unittest.TestCase):
    def exercise(self, report, checks):
        script = (
            read("recap.js")
            + "\n"
            + read("film.js")
            + "\nconst assert=require('node:assert/strict');"
            + "const report=JSON.parse(require('node:fs').readFileSync(0,'utf8'));"
            + "const d=recapOf(report),code=packRecap(d),again=unpackRecap(code);"
            + "assert.deepEqual(d,again);"
            + "assert.equal(recapLink(d),yearbookSite+code);"
            + checks
        )
        subprocess.run(
            ["node", "-e", script], cwd=ROOT, check=True, input=json.dumps(report), text=True
        )

    def test_demo_all_chapters_and_tamper_detection(self):
        self.exercise(
            sample(2026),
            """
            assert.equal(filmChapters(d).length,10);
            assert.ok(code.length<300);
            assert.ok(/^Y1[A-Za-z0-9_-]+$/.test(code));
            for(const value of [code.slice(0,-2),code+'A', code.slice(0,10)+'Z'+code.slice(11),
              'https://example.org','Y1/invalid','v2','',null,'Y1'+'Q'.repeat(1201)])
               assert.throws(()=>unpackRecap(value));
        """,
        )

    def test_all_sources_are_supported_and_raw_details_do_not_travel(self):
        b = Book(2026, "Europe/London")
        for source in SOURCES:
            b.add(
                b.run(source, "canary", project="canary"),
                "2026-03-31",
                turns=1,
                usage=Usage(10, 1, 2),
                tools=["canary"],
            )
        report = b.report()
        report["warnings"]["canary"] = 5
        self.exercise(
            report,
            """
           assert.equal(sharedTools.length,report.sources.length);
           for(const privateField of ['canary','2026-03-31','Europe/London'])
             assert(!JSON.stringify(again).includes(privateField));
           for(const key of ['warnings','projects','hours','files','models','toolKinds']) assert(!Object.hasOwn(again,key));
           assert.equal(d.streak,1);
           assert.equal(d.days,1);
        """,
        )

    def test_active_days_are_a_union_and_links_only_include_counts(self):
        b = Book(2026, "UTC")
        b.add(b.run("claude", "a"), "2026-03-01", turns=1)
        b.add(b.run("claude", "a"), "2026-03-02", turns=1)
        b.git = {**sample(2026)["git"], "days": {"2026-03-02": 3, "2026-03-03": 2}}
        self.exercise(
            b.report(),
            """
           assert.deepEqual([d.days,d.agentDays,d.gitDays,d.streak],[3,2,2,3]);
           assert(!JSON.stringify(again).includes('2026-03-01'));
           assert.throws(()=>unpackRecap(packRecap({...d,agentDays:0})));
           assert.throws(()=>unpackRecap(packRecap({...d,gitDays:4})));
           delete report.git.days;
           const old=recapOf(report);
           assert.equal(old.days,2);
           assert.deepEqual(unpackRecap(packRecap(old)),old);
        """,
        )

    def test_big_counts_git_only_and_single_readings(self):
        b = Book(2024, "UTC")
        b.git = sample(2024)["git"]
        self.exercise(
            b.report(), "assert.deepEqual(filmChapters(d),['My year','Git','Highlights'])"
        )
        run = b.run("local", "a")
        b.add(run, "2024-02-29", usage=Usage(2**49, 0, 0))
        b.add(run, "2024-03-01", turns=1)
        self.exercise(
            b.report(),
            """
            assert.equal(d.streak,2);assert.equal(d.tokens,2**49);
            assert.equal(d.sessions,1);
            assert(!filmChapters(d).includes('My lineup'));
        """,
        )

    def test_summary_cannot_contain_out_of_range_values(self):
        self.exercise(
            sample(2026),
            """
          for(const patch of [{streak:400},{peak:24},{days:367},{coding:5000000},
              {sources:[['unknown',1,0]]},{cached:d.tokens+1},{year:10000},{repos:d.commits+1}])
            assert.throws(()=>recapLink({...d,...patch}));
        """,
        )
