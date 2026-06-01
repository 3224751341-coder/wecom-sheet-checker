#!/usr/bin/env python3
"""检查企微在线表格：指定列谁填了谁没填。
用法: python3 check_column.py "<表格URL>" "<列名>"
示例: python3 check_column.py "https://doc.weixin.qq.com/sheet/..." "回访结果"
前提: Chrome 开着 --remote-debugging-port=9222
"""
import sys, time, subprocess, json, re
from collections import Counter
from playwright.sync_api import sync_playwright

def check_column(url, target_col):
    with sync_playwright() as p:
        browser = p.chromium.connect_over_cdp("http://127.0.0.1:9222")

        # 找或复用页面（全程后台，不抢焦点）
        page = None
        page_id = re.search(r'sheet/([a-zA-Z0-9_-]+)', url).group(1)[:20]

        # 1. 优先匹配已打开的同文档页面
        for p_check in browser.contexts[0].pages:
            if page_id in p_check.url:
                page = p_check
                break

        # 2. 其次复用任意企微页面，原地跳转（不会弹窗）
        if not page:
            for p_check in browser.contexts[0].pages:
                if "doc.weixin.qq.com" in p_check.url:
                    page = p_check
                    page.goto(url, wait_until="domcontentloaded", timeout=20000)
                    break

        # 3. 没有企微页面才新建（极少情况）
        if not page:
            page = browser.contexts[0].new_page()
            page.goto(url, wait_until="domcontentloaded", timeout=20000)

        time.sleep(5)

        # 从 cellDataGrid 拿全量数据（绕过筛选）
        result = page.evaluate("""(colName) => {
            const sheet = window.SpreadsheetApp.workbook.worksheetManager.sheetList[0];
            const grid = sheet.cellDataGrid;
            const rows = sheet.getRowCount();
            const cols = sheet.getColCount();
            const blockH = grid.blockHeight;

            // 找到目标列索引
            let colIdx = -1;
            // 读表头
            for (let blk = 0; blk < grid._kK.length; blk++) {
                const ao = grid._kK[blk][0]?._Ao;
                if (!ao || !ao[0]) continue;
                const headerRow = ao[0];
                for (let c = 0; c < headerRow.length; c++) {
                    if (headerRow[c]?.value && String(headerRow[c].value).includes(colName)) {
                        colIdx = c;
                        break;
                    }
                }
                if (colIdx >= 0) break;
            }

            if (colIdx < 0) return {error: '找不到列: ' + colName};

            // 找到顾问名列
            let nameCol = -1;
            for (let blk = 0; blk < grid._kK.length; blk++) {
                const ao = grid._kK[blk][0]?._Ao;
                if (!ao || !ao[0]) continue;
                const headerRow = ao[0];
                for (let c = 0; c < headerRow.length; c++) {
                    if (headerRow[c]?.value && String(headerRow[c].value).includes('顾问')) {
                        nameCol = c;
                        break;
                    }
                }
                if (nameCol >= 0) break;
            }

            // 读全量数据
            const data = [];
            for (let blk = 0; blk < grid._kK.length; blk++) {
                const ao = grid._kK[blk][0]?._Ao;
                if (!ao) continue;
                for (let i = 0; i < ao.length; i++) {
                    const globalRow = blk * blockH + i;
                    if (globalRow >= rows) continue;
                    if (globalRow === 0) continue; // skip header
                    const rowCells = ao[i];
                    if (!rowCells) continue;

                    const name = (rowCells[nameCol]?.value || '').toString().trim();
                    const val = rowCells[colIdx]?.value;
                    const cellVal = val !== undefined && val !== null ? val.toString().trim() : '';

                    if (name && name !== '均值:' && name !== '求和:' && name !== '计数:') {
                        data.push({name, filled: cellVal !== '' && cellVal !== '0', value: cellVal});
                    }
                }
            }
            return {data, colIdx, nameCol, colName};
        }""", target_col)

        if result.get('error'):
            print(f"❌ {result['error']}")
            browser.close()
            return

        data = result['data']
        col_name = result.get('colName', target_col)

        # 统计
        filled = Counter()
        unfilled = Counter()
        for d in data:
            if d['filled']:
                filled[d['name']] += 1
            else:
                unfilled[d['name']] += 1

        print(f"\n📋 列「{col_name}」填写情况：\n")
        print(f"{'顾问':<12} {'总条数':>5} {'已填':>5} {'未填':>5} {'填写率':>8}")
        print("-" * 42)

        all_names = sorted(set(list(filled.keys()) + list(unfilled.keys())))
        for name in all_names:
            f = filled.get(name, 0)
            u = unfilled.get(name, 0)
            total = f + u
            rate = f"{f/total:.0%}" if total > 0 else "-"
            print(f"{name:<12} {total:>5} {f:>5} {u:>5} {rate:>8}")

        # 只显示未填写的人
        print(f"\n⚠️ 未填写「{col_name}」的顾问：")
        empties = [n for n in all_names if unfilled.get(n, 0) > 0]
        if empties:
            for n in empties:
                print(f"  • {n} ({unfilled[n]}条全空)")
        else:
            print("  全部已填 ✅")

        browser.close()

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("用法: python3 check_column.py \"<表格URL>\" \"<列名>\"")
        print("示例: python3 check_column.py \"https://doc.weixin.qq.com/sheet/...\" \"回访结果\"")
        sys.exit(1)
    check_column(sys.argv[1], sys.argv[2])
