r"""Desktop acceptance: real Qt WebEngine WebGL 2 shaders and pixels.

Run on a Windows desktop with Qt and graphics drivers installed:
    .venv\Scripts\python.exe preview_gpu_smoke.py
"""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from PySide6.QtCore import QTimer
from PySide6.QtWebEngineCore import QWebEngineProfile, QWebEngineUrlScheme
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import QApplication
from aligner_desktop import VIEWER, ViewerContent, ViewerPage, ViewerRequests
from nms_base_align_3d import render_editor_data


def main():
    os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = (
        "--disable-background-networking --disable-component-update "
        "--disable-sync --no-pings --no-proxy-server "
        '--host-resolver-rules="MAP * ~NOTFOUND"'
    )
    scheme = QWebEngineUrlScheme(b"aligner")
    scheme.setSyntax(QWebEngineUrlScheme.Syntax.Host)
    QWebEngineUrlScheme.registerScheme(scheme)
    app = QApplication(["Aligner WebGL smoke test"])

    def part(id_, position):
        return {"ObjectID": id_, "Position": position, "Up": [0, 2, 0], "At": [0, 0, 1]}

    base = {"GalacticAddress": "synthetic", "Position": [0, 0, 0], "Forward": [0, 0, 1],
            "Objects": [part("^BASE_FLAG", [-5, 0, 0]), part("^TEST", [0, 0, 0]), part("^PIVOT", [-4, 0, 0])]}
    with TemporaryDirectory() as directory:
        folder = Path(directory)
        (folder / "manifest.json").write_text(json.dumps({"schema": 1, "parts": {"TEST": "mesh.json"}}))
        (folder / "mesh.json").write_text(json.dumps({"vertices": [[-1, -1, 0], [1, -1, 0], [0, 1, 0]],
                                                    "indices": [0, 1, 2]}))
        html = render_editor_data(base, None, [[2, 2], [1, 1]], models_folder=folder)

    profile = QWebEngineProfile(app)
    requests = ViewerRequests(profile)
    profile.setUrlRequestInterceptor(requests)
    content = ViewerContent(profile)
    content.html = html.encode("utf-8")
    profile.installUrlSchemeHandler(b"aligner", content)
    view = QWebEngineView()
    page = ViewerPage(profile, view)
    view.setPage(page)
    view.resize(1100, 700)
    outcome = {"ok": False}

    def done(value):
        print("Real WebGL check:", value, flush=True)
        try:
            result = json.loads(value)
            outcome["ok"] = (result["triangles"] == 2 and result["original"][3] == 255
                             and result["proposed"][3] == 255 and result["proposed"][2] > result["proposed"][0])
        except (ValueError, TypeError, KeyError):
            pass
        app.quit()

    def loaded(ok):
        if not ok:
            app.quit()
            return
        page.runJavaScript("""(()=>{try{
          if($('lockBase').checked)$('lockBase').click();$('display').value='shapes';$('renderer').value='gpu';
          camera.yaw=0;camera.pitch=0;camera.center=[0,0,0];camera.zoom=70;camera.pan=[0,0];
          $('tx').value=3;draw();
          if(!gpu)return JSON.stringify({error:gpuFailure||'No GPU renderer'});
          const out=previewResult(),[a,b]=pair();
          const layers=[renderLayer(DATA.before.Objects,true,a,b),renderLayer(out.Objects,false,a,b)];
          const result=gpu.render(layers,camera,span,canvas.clientWidth,canvas.clientHeight,1,project);
          const sample=(x,y)=>{const pixel=new Uint8Array(4),gl=gpu.gl;
            gl.readPixels(x,y,1,1,gl.RGBA,gl.UNSIGNED_BYTE,pixel);return [...pixel]};
          const x=Math.floor(gpuCanvas.width/2),y=Math.floor(gpuCanvas.height/2);
          const p1=sample(x,y),p2=sample(x+1,y);
          return JSON.stringify({original:p1[3]?p1:p2,proposed:sample(x+210,y),
            triangles:result.triangles,adapter:gpu.renderer,software:gpu.software});
        }catch(e){return JSON.stringify({error:String(e)})}})()""", done)

    view.loadFinished.connect(loaded)
    view.show()
    view.load(VIEWER)
    QTimer.singleShot(20000, app.quit)
    app.exec()
    view.close()
    assert outcome["ok"], "WebGL pixel verification did not pass; check GPU/Qt availability."


if __name__ == "__main__":
    main()
