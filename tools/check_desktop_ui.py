"""桌面界面离线回归。安装 Playwright 和 Edge 后执行 python tools/check_desktop_ui.py。"""
from pathlib import Path

from playwright.sync_api import sync_playwright


def main():
    agent = Path(__file__).resolve().parents[1] / "agent"
    html = (agent / "studio.html").read_text("utf8")
    html = html.replace("/*DESK_CSS*/", (agent / "desk.css").read_text("utf8"))
    html = html.replace("/*DESK_JS*/", (agent / "desk.js").read_text("utf8"))
    # 只替换启动时的数据源。浏览器不访问本机服务、工程文件或外部站点。
    fixture = """<script>
    const board={id:'TEST',name:'布局测试',chip:'TEST',size_mm:[32,52],layers:2}
    window.fetch=async path=>{
      const data=path==='/init'?{catalog:[board],config:{},history:[]}: {}
      return {json:async()=>({data})}
    }
    </script>"""
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="msedge", headless=True)
        page = browser.new_page(reduced_motion="reduce", offline=True)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.set_content(html.replace("<main>", fixture + "<main>"))
        page.wait_for_function("catalog.length===1", timeout=5000)
        for width, height in [(320, 680), (390, 840), (768, 768), (920, 900),
                              (1280, 720), (1366, 900)]:
            page.set_viewport_size({"width": width, "height": height})
            for mode in ("timer", "mcu", "signal", "patch", "lamp"):
                page.evaluate("mode=>choose(mode)", mode)
                assert page.locator(".modes [aria-pressed=true]").count() == 1
                assert page.locator("button.primary:visible").count() == 1
                assert page.evaluate("""()=>{
                  const main=document.querySelector('main')
                  return document.documentElement.scrollWidth<=innerWidth &&
                    main.scrollWidth<=main.clientWidth+1 &&
                    $('first').scrollWidth<=$('first').clientWidth+1
                }"""), (width, mode)
                if width >= 1280 and mode == "timer":
                    assert page.evaluate("""$('plan').getBoundingClientRect().bottom
                        <=document.querySelector('main').getBoundingClientRect().bottom""")
        page.evaluate("choose('timer')")
        page.check("#confirmed")
        page.fill("#hz", "2")
        assert not page.is_checked("#confirmed")
        page.evaluate("costPanel()")
        page.set_viewport_size({"width": 390, "height": 840})
        checks = page.evaluate("""async()=>{
          const control=[], result={}
          post=()=>new Promise(resolve=>control.push(resolve))
          const sample=ref=>({rows:[{ref,price:'10000',qty:1}],warnings:[]})
          const first=readCost(),second=readCost()
          control[1](sample('R2'));await second
          control[0](sample('R1'));await first
          result.latest=costRows[0].ref==='R2'
          const area=document.querySelector('#quote .scroll')
          result.narrow=area.scrollWidth<=area.clientWidth+1
          $('qty').value='100000'
          result.limit=calc()&&$('sum').innerText.includes('1,000,000,000.00')
          document.querySelector('.cost').value='10000.000001'
          result.over=!calc()&&$('quote').querySelector('button').disabled
          $('qty').value='1'
          const save=saveCost()
          await saveCost()
          result.lock=control.length===3&&$('qty').disabled&&$('bomPath').disabled
          control[2]({path:'测试文件.csv'});await save
          result.unlock=!$('qty').disabled&&!$('bomPath').disabled
          const reading=readCost()
          const rows=['0.10','0.20','0',''].map((price,i)=>({price,qty:1,ref:'R'+i}))
          control[3]({rows,warnings:[]});await reading
          $('maxcost').value='0.30'
          result.equal=calc()&&$('sum').className==='tip'&&$('sum').innerText.includes('0.30')
          result.zero=$('sum').innerText.includes('1 行待询价')
          const units=document.querySelectorAll('.cost')
          units[0].value='0.000001';units[1].value='0.000001'
          $('qty').value='3';$('maxcost').value='0.000005'
          result.micro=calc()&&$('sum').className==='warn'&&$('sum').innerText.includes('0.000006')
          return result
        }""")
        assert all(checks.values()), checks
        assert not errors, errors
        browser.close()
    print("通过 30 种桌面布局、变更后重新确认、BOM 精度、重复提交和乱序响应检查。")


if __name__ == "__main__":
    main()
