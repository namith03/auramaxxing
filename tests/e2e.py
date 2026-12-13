"""End-to-end check for index.html.

The league is stored inside the page (<script id="league-state">); every save calls
claude.use("artifact").publish(html) and all open views reload to the new version.
This test mocks that runtime: publish() captures the HTML, and the test "reloads" by
opening the published HTML in the same tab (sessionStorage survives, like a real reload).

Scenarios: owner sees seeded rider · friend joins · wrong-resort GPX refused · GPX + stunt + photo + summary → story card + photo + summary ·
save collision (conflict) is merged · view-only friend can't join · refused save shows
an error and no false "welcome".

Run:  pip install playwright && playwright install chromium && python tests/e2e.py
"""
import datetime, functools, http.server, json, pathlib, re, shutil, sys, tempfile, threading
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "tests" / "data"
TMP = pathlib.Path(tempfile.mkdtemp())
# Serve pages over http (like claude.ai serves https): file:// pages lose sessionStorage on reload in headless Chromium.
BASE = TMP / "base.html"
# Fixed fixture: tests never depend on the crew's real league data embedded in index.html
FIXTURE = '{"v":1,"riders":{"u_4uSl0uJsujC9TM8JnYSHuw":{"days":{},"drink":"beer","emoji":"🐺","joined":1796580271050,"name":"NamSnow","prep":{},"updated":1796582986305}}}'
BASE.write_text(re.sub(r'(<script type="application/json" id="league-state">)[\s\S]*?(</script>)',
                       lambda m: m.group(1) + FIXTURE + m.group(2), (ROOT / "index.html").read_text(), count=1))
_srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(TMP)))
_srv.RequestHandlerClass.log_message = lambda *a: None
threading.Thread(target=_srv.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{_srv.server_address[1]}/"
def url(p): return URL + p.name
DAY = datetime.datetime(2026, 12, 13, 16, 0, tzinfo=datetime.timezone(datetime.timedelta(hours=-5)))

def mock(uid, can_edit=True, fail=None):
    return """
(()=>{ const CFG=%s;
 let n=0, conflictOnce=CFG.fail==="conflict"&&!sessionStorage.getItem("__c");
 const artifact={publish:async(html)=>{
   if(CFG.fail==="not_writer") { const e=new Error("not_writer"); e.code="not_writer"; throw e; }
   if(conflictOnce){ sessionStorage.setItem("__c","1"); window.__conflict=true; const e=new Error("conflict"); e.code="conflict"; throw e; }
   window.__published=html; }};
 const assets={upload:async()=>({id:"img"+Date.now()+(n++)}),delete:async()=>{}};
 const downloads={save:async(r)=>{ window.__saved_file={name:r.filename,size:r.data.size}; return {status:"saved"}; }};
 const room={presence:(p)=>{ window.__presence=p; }, onPeers:(fn)=>{ window.__peersCb=fn; }};
 const user={id:async()=>CFG.uid,isOwner:async()=>CFG.uid==="u_4uSl0uJsujC9TM8JnYSHuw",canEdit:async()=>CFG.canEdit,can:async()=>CFG.canEdit};
 window.claude={use:async(name)=>({artifact,user,assets,room,downloads})[name]||null};
 window.fetch=async()=>({ok:true,text:async()=>await window.getSrc()});
})();""" % json.dumps({"uid": uid, "canEdit": can_edit, "fail": fail})

class Tab:
    def __init__(self, browser, uid, **kw):
        self.ctx = browser.new_context(viewport={"width": 390, "height": 860})
        self.pg = self.ctx.new_page()
        self.errs = []
        self.pg.on("pageerror", lambda e: self.errs.append(str(e)))
        self.pg.clock.install(time=DAY)
        self.cur = BASE
        self.pg.expose_function("getSrc", lambda: self.cur.read_text())
        self.pg.add_init_script(mock(uid, **kw))
    def open(self, path, hash="#home"):
        same = getattr(self, "_opened", None) == path
        self.cur = path; self._opened = path
        self.pg.goto(url(path) + hash)
        if same: self.pg.reload()   # same file + new #hash is not a navigation: force one real reload
        self.pg.wait_for_timeout(400)
    def reload_published(self, hash="#home"):
        """Simulate the platform reload after a successful publish."""
        try: self.pg.wait_for_function("window.__published", timeout=15000)
        except Exception:
            sys.exit("FAIL: no publish at %s%s state=%r ss=%r" % (self.cur.name, hash, self.pg.evaluate("({mode:__aura.mode,me:__aura.me,ids:__aura.riderIds,saving:__aura.saving})"), self.pg.evaluate("Object.keys(sessionStorage)")))
        html = self.pg.evaluate("window.__published")
        p = TMP / f"v{len(list(TMP.glob('v*.html')))}.html"; p.write_text(html)
        self.open(p, hash); return p
    def board(self):
        self.pg.goto(url(self.cur) + "#league"); self.pg.wait_for_timeout(300)
        return self.pg.inner_text("#lBoard")

def check(cond, msg):
    if not cond: sys.exit("FAIL: " + msg)

def main():
    with sync_playwright() as p:
        b = p.chromium.launch()

        # 1. Owner opens: seeded NamSnow is on the board, status is Live
        own = Tab(b, "u_4uSl0uJsujC9TM8JnYSHuw"); own.open(BASE)
        check("Live" in own.pg.inner_text("#aStatus"), "owner not live")
        check("NamSnow" in own.board(), "seeded rider missing")

        # 2. Friend joins from his own account -> publish -> reload: both riders present
        nav = Tab(b, "u_naveen"); nav.open(BASE, "#gear")
        nav.pg.fill("#jName", "Naveen"); nav.pg.click('[data-dr="chai"]'); nav.pg.click("#jGo")
        v1 = nav.reload_published()
        board = nav.board(); check("Naveen" in board and "NamSnow" in board, "join not saved: " + board)
        check(nav.pg.inner_text("#meName") == "Naveen", "chip not updated")

        # 3. GPX + stunt + photo + summary, each saved via publish/reload
        nav.pg.goto(url(v1) + "#gpx"); nav.pg.wait_for_timeout(300)
        nav.pg.set_input_files("#gpxIn", str(DATA / "pats-peak-sample.gpx")); nav.pg.wait_for_timeout(400)
        check(nav.pg.is_disabled("#gpxApply") and "km away" in nav.pg.inner_text("#gpxOut"), "GPX from the wrong resort must be refused")
        nav.pg.set_input_files("#gpxIn", str(DATA / "ragged-sample.gpx")); nav.pg.wait_for_timeout(400)
        nav.pg.click("#gpxApply"); v2 = nav.reload_published("#log")
        nav.pg.click('[data-inc="s"]'); v3 = nav.reload_published("#log")
        nav.pg.set_input_files("#phIn", [str(DATA / "photo-sample.jpg")]); v4 = nav.reload_published("#log")
        nav.pg.fill("#sumIn", "Ragged was icy but fun"); nav.pg.click('[data-savesum="1"]'); v5 = nav.reload_published("#log")
        # story card opens by itself after the summary save, renders 1080x1920, and saves through downloads
        nav.pg.wait_for_selector("img.cardimg", timeout=15000)
        dims = nav.pg.evaluate("[document.querySelector('img.cardimg').naturalWidth, document.querySelector('img.cardimg').naturalHeight]")
        check(dims == [1080, 1920], "story card size " + str(dims))
        nav.pg.click('[data-csave="1"]'); nav.pg.wait_for_function("window.__saved_file", timeout=5000)
        f = nav.pg.evaluate("window.__saved_file"); check(f["name"] == "snowmaxxing-ragged-mountain-2026-12-13.png" and f["size"] > 50000, "saved card " + str(f))
        check("Saved" in nav.pg.inner_text("#cardMsg"), "no saved message")
        nav.pg.click('[data-cx="1"]'); check(not nav.pg.evaluate("!!document.getElementById('cardOv')"), "card did not close")
        st = json.loads(re.search(r'id="league-state">(.*?)</script>', v5.read_text(), re.S).group(1))
        d = st["riders"]["u_naveen"]["days"]["d1"]
        check(d["gpx"]["n"] == {"g": 2, "b": 2, "k": 1, "d": 1}, "gpx counts " + str(d.get("gpx")))
        check(d.get("s") == 1 and len(d.get("photos", [])) == 1 and d.get("summary") == "Ragged was icy but fun", "day entry " + str(d))
        check("390" in nav.board(), "score should be 290 GPX + 100 stunt")
        check("NamSnow" in json.dumps(st), "other rider lost during saves")

        # 4. Collision: first publish is rejected as conflict; after reload the edit is re-applied and saved
        col = Tab(b, "u_priya", fail="conflict"); col.open(v5, "#gear")
        col.pg.fill("#jName", "PowderPriya"); col.pg.click("#jGo")
        col.pg.wait_for_function("window.__conflict===true", timeout=15000)
        col.open(v5, "#home")                       # platform reloads to the winning version
        v6 = col.reload_published()                 # resume() re-applies and publishes again
        check("PowderPriya" in col.board() and "Naveen" in col.board(), "collision merge failed")

        # 5. View-only friend: can still join (kept on phone, pending), copies entry code; owner imports it
        ro = Tab(b, "u_viewer", can_edit=False); ro.open(v6, "#home")
        check(ro.pg.is_visible("#hJoin"), "Home join card hidden for sync-mode friend")
        ro.pg.goto(url(ro.cur) + "#log"); ro.pg.wait_for_timeout(200)
        check(ro.pg.is_visible("#logJoin"), "Log join card hidden for sync-mode friend")
        ro.pg.goto(url(ro.cur) + "#gear"); ro.pg.wait_for_timeout(200)
        check("Offline sync mode" in ro.pg.inner_text("#aStatus"), "pending status: " + ro.pg.inner_text("#aStatus"))
        ro.pg.fill("#jName", "ViewerVik"); ro.pg.click("#jGo"); ro.pg.wait_for_timeout(500)
        check("pending sync" in ro.board(), "pending badge missing")
        ro.pg.goto(url(ro.cur) + "#gear"); ro.pg.wait_for_timeout(300)
        code = ro.pg.input_value("#gCode"); check(code.startswith("AURA1."), "no entry code")
        own.open(v6, "#league"); own.pg.wait_for_timeout(300)
        check(own.pg.is_visible("#lImport"), "owner import card hidden")
        own.pg.fill("#lCodes", "hey here's mine " + code); own.pg.click("#lImpBtn")
        v7 = own.reload_published("#league")
        check("ViewerVik" in own.board(), "import failed")

        # 6. Refused save: falls back to pending (nothing lost); owner's open app syncs it via the live relay
        bad = Tab(b, "u_bad", fail="not_writer"); bad.open(v7, "#gear")
        bad.pg.fill("#jName", "Ghost"); bad.pg.click("#jGo"); bad.pg.wait_for_function("window.__presence", timeout=15000)
        check("pending sync" in bad.board(), "refused join should be kept as pending")
        pres = bad.pg.evaluate("window.__presence"); check(pres and pres["aura"]["r"]["name"] == "Ghost", "no relay presence")
        own.pg.evaluate("window.__published=null")
        own.open(v7, "#league"); own.pg.wait_for_timeout(300)
        own.pg.evaluate("p => window.__peersCb([{presence:p}])", pres)
        v8 = own.reload_published("#league")
        brd = own.board(); check("Ghost" in brd and "ViewerVik" in brd and "Naveen" in brd, "relay sync failed: " + brd)
        bad.open(v8, "#home"); check("pending sync" not in bad.board(), "pending should clear once synced")

        # 7. Scroll position survives a save reload (checklist far down the Profile tab)
        sc = Tab(b, "u_4uSl0uJsujC9TM8JnYSHuw"); sc.open(v8, "#gear")
        sc.pg.locator('[data-prep="p24"]').scroll_into_view_if_needed(); sc.pg.wait_for_timeout(300)
        y0 = sc.pg.evaluate("scrollY"); check(y0 > 800, "checklist should be far down: %r" % y0)
        sc.pg.click('[data-prep="p24"]'); sc.pg.wait_for_timeout(300)
        sc.reload_published("#gear"); sc.pg.wait_for_timeout(500)
        y1 = sc.pg.evaluate("scrollY"); check(abs(y1 - y0) < 60, "scroll jumped from %r to %r" % (y0, y1))
        check('aria-pressed="true"' in sc.pg.inner_html("#aPrep"), "checklist tick not saved")
        sc.pg.goto(url(sc.cur) + "#home"); sc.pg.wait_for_timeout(200)
        check(sc.pg.evaluate("scrollY") == 0, "switching tabs should start at the top")

        # 8. Help demo still adds up
        own.pg.goto(url(BASE) + "#help"); own.pg.wait_for_timeout(200)
        check(own.pg.inner_text("#dmTot").startswith("445"), "demo total")

        errs = own.errs + nav.errs + col.errs + ro.errs + bad.errs
        b.close()
    if errs: sys.exit("Page errors: " + "; ".join(errs))
    print("e2e OK")

if __name__ == "__main__":
    main()
