"""End-to-end check for index.html.

Mocks claude.ai's page runtime (window.claude.use -> db, user, assets), freezes the
clock on a resort day, then joins, applies a GPX, logs a stunt, uploads photos and
writes a summary. Fails on any page error or wrong score.

Run:  pip install playwright && playwright install chromium && python tests/e2e.py
"""
import datetime, pathlib, sys
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
URL = (ROOT / "index.html").as_uri()
DATA = ROOT / "tests" / "data"

MOCK = """
(()=>{ const store={}; let subs=[];
 const snap=()=>({docs:Object.entries(store).map(([id,d])=>({id,data:()=>JSON.parse(JSON.stringify(d))}))});
 const emit=()=>subs.forEach(f=>f(snap()));
 const db={collection:()=>({onSnapshot:(cb)=>{subs.push(cb); setTimeout(()=>cb(snap()),50); return ()=>{};},
   doc:(id)=>({set:async(d)=>{store[id]=JSON.parse(JSON.stringify(d)); window.__saved=store; emit();},
               delete:async()=>{delete store[id]; emit();}})})};
 store["friend"]={name:"PowderPriya",emoji:"🐧",drink:"beer",days:{d1:{st:"went",g:2,b:4,k:1,f:1,summary:"Corduroy heaven."}}};
 let n=0; const assets={upload:async()=>({id:"a"+(++n)}),delete:async()=>{}};
 const user={id:async()=>"me",isOwner:async()=>true,can:async()=>true};
 window.claude={use:async(name)=>({db,user,assets})[name]||null};
})();
"""

def main():
    errs = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 390, "height": 860})
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.add_init_script(MOCK)
        # Sun Dec 13 2026, 4pm Eastern: day d1 (Pats Peak) is unlocked
        pg.clock.install(time=datetime.datetime(2026, 12, 13, 16, 0, tzinfo=datetime.timezone(datetime.timedelta(hours=-5))))
        pg.goto(URL + "#gear"); pg.wait_for_timeout(400)
        assert "Live" in pg.inner_text("#aStatus"), pg.inner_text("#aStatus")
        pg.fill("#jName", "SendItSam"); pg.click('[data-dr="chai"]'); pg.click("#jGo"); pg.wait_for_timeout(300)
        pg.goto(URL + "#gpx"); pg.set_input_files("#gpxIn", str(DATA / "pats-peak-sample.gpx")); pg.wait_for_timeout(400)
        pg.click("#gpxApply"); pg.wait_for_timeout(400)
        pg.click('[data-inc="s"]'); pg.wait_for_timeout(200)          # +100 stunt (manual, kept with GPX)
        pg.set_input_files("#phIn", [str(DATA / "photo-sample.jpg")]); pg.wait_for_timeout(800)
        pg.fill("#sumIn", "Test summary"); pg.wait_for_timeout(1200)
        day = pg.evaluate("window.__saved.me.days.d1")
        # sample GPX = 2 green, 2 blue, 1 black, 1 double black -> 100+40+60+40+50 = 290, +100 stunt
        assert day["gpx"]["n"] == {"g": 2, "b": 2, "k": 1, "d": 1}, day["gpx"]
        assert len(day["photos"]) == 1 and day["summary"] == "Test summary", day
        pg.goto(URL + "#league"); pg.wait_for_timeout(300)
        board = pg.inner_text("#lBoard")
        assert "390" in board and "295" in board, board          # Priya: 100+40+120+40-5
        pg.goto(URL + "#help"); pg.wait_for_timeout(200)
        assert pg.inner_text("#dmTot").startswith("445"), pg.inner_text("#dmTot")
        b.close()
    if errs:
        sys.exit("Page errors: " + "; ".join(errs))
    print("e2e OK")

if __name__ == "__main__":
    main()
