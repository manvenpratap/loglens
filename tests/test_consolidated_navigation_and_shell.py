"""
test_consolidated_navigation_and_shell.py — Consolidated Regression Test Suite
Merges and deduplicates tests from: test_01_onboarding.py, test_02_view_navigation.py, test_04_command_palette.py, test_20_demo_showcase.py, test_22_two_tier_navigation.py
"""
import os
import re
import json
import tempfile
import pytest
import asyncio
from playwright.async_api import expect, Page
from conftest import APP_URL, DISMISS_ONBOARDING_JS, DEMO_TREES_JS, assert_no_critical_errors


@pytest.mark.asyncio
async def test_onboarding_overlay_shown_on_load(blank_page):
    """Onboarding overlay must be visible before any interaction."""
    ob = blank_page.locator('#ob-ov')
    await expect(ob).to_be_visible(timeout=5000)
@pytest.mark.asyncio
async def test_demo_load_dismisses_onboarding_and_renders_results(blank_page):
    """Clicking Try Demo loads sample data, hides onboarding, and activates results container."""
    page = blank_page
    demo_btn = page.locator('#ob-btn-demo')
    await expect(demo_btn).to_be_visible(timeout=5000)
    await demo_btn.click()
    await expect(page.locator('#ob-ov')).to_be_hidden(timeout=15000)
    await expect(page.locator('#res .res-split')).to_be_visible(timeout=15000)
    await expect(page.locator('#res')).to_be_visible()
@pytest.mark.asyncio
async def test_empty_state_guide_injected(blank_page):
    """
    With no data and onboarding dismissed, navigating to gantt should show
    the #emp empty state enriched with the 3-step guide (Phase 10).
    """
    page = blank_page
    # Dismiss onboarding without loading data
    await page.evaluate(DISMISS_ONBOARDING_JS)
    # Switch to gantt view (no data)
    await page.evaluate("() => { if (typeof UI !== 'undefined') UI.svm('gantt'); }")
    await page.wait_for_timeout(400)

    emp = page.locator('#emp')
    await expect(emp).to_be_visible(timeout=3000)

    # Guide should be injected by Phase 10 patch
    guide = page.locator('.emp-guide')
    await expect(guide).to_be_visible(timeout=3000)

    steps = page.locator('.emp-guide-step')
    assert await steps.count() == 3, 'Expect exactly 3 step cards in guide'
@pytest.mark.asyncio
async def test_empty_state_shortcuts_strip(blank_page):
    """Shortcut hint chips must render in the first-run guide."""
    page = blank_page
    await page.evaluate(DISMISS_ONBOARDING_JS)
    await page.evaluate("() => { if (typeof UI !== 'undefined') UI.svm('gantt'); }")
    await page.wait_for_timeout(400)

    shortcuts = page.locator('.emp-shortcut')
    count = await shortcuts.count()
    assert count >= 3, f'Expected at least 3 shortcut chips, got {count}'
@pytest.mark.asyncio
async def test_settings_tab_shows_panel(page_with_data):
    """Clicking Settings tab must show #p-cfg with display:flex."""
    page = page_with_data
    await page.click('.vt[data-v="cfg"]')
    await page.wait_for_timeout(400)

    p_cfg = page.locator('#p-cfg')
    await expect(p_cfg).to_be_visible(timeout=3000)
    display = await page.evaluate(
        "() => getComputedStyle(document.getElementById('p-cfg')).display"
    )
    assert display == 'flex', f'#p-cfg display should be flex, got {display}'
@pytest.mark.asyncio
async def test_help_tab_shows_panel(page_with_data):
    """Clicking Help tab must show #p-hlp."""
    page = page_with_data
    await page.click('.vt[data-v="hlp"]')
    await page.wait_for_timeout(400)
    await expect(page.locator('#p-hlp')).to_be_visible(timeout=3000)
@pytest.mark.asyncio
async def test_switching_tabs_hides_previous_panel(page_with_data):
    """Switching from Settings to Help must hide the Settings panel."""
    page = page_with_data
    await page.click('.vt[data-v="cfg"]')
    await page.wait_for_timeout(300)
    await page.click('.vt[data-v="hlp"]')
    await page.wait_for_timeout(300)

    # #p-cfg should be gone or hidden from #res
    cfg_in_res = page.locator('#res #p-cfg')
    if await cfg_in_res.count() > 0:
        assert not await cfg_in_res.is_visible(), '#p-cfg should be hidden when Help is active'
@pytest.mark.asyncio
async def test_split_view_activates_splitter(page_with_data):
    """Split view must render the #sp-hdl drag handle."""
    page = page_with_data
    await page.click('.vt[data-v="split"]')
    await page.wait_for_timeout(400)
    await expect(page.locator('#sp-hdl')).to_be_visible(timeout=3000)

@pytest.mark.asyncio
async def test_split_view_auto_alignment_and_sync_scroll(page_with_data):
    """Split view rows must auto-align vertically and auto-scroll in sync on both sides."""
    page = page_with_data
    # Inject 40 rows to ensure both sides have ample scrollable overflow
    await page.evaluate("""() => {
        const _t0 = Date.now() - 10000;
        const _mk = (i, thr, lvl, dur, cid) => ({
            id: 'n' + i,
            ruleId: 'r1', ruleName: 'Op-' + i,
            elementName: 'Element-' + i, payload: '{}',
            thread: thr, timestamp: _t0 + i * 300, duration: dur,
            endTimestamp: _t0 + i * 300 + dur,
            behavior: 'push', level: lvl,
            slaBreached: (dur > 2000),
            correlationId: cid || 'trace-' + (i % 3 + 1),
            rawLine: 'line ' + i, events: [], visualStyle: {}
        });
        S.trees.main = Array.from({length: 40}, (_, i) => _mk(i, 'main', 'INFO', 200, 'TX-A' + (i % 3)));
        UI.render(S.trees, S.threads, S.stats);
        UI.svm('split');
    }""")
    await page.wait_for_timeout(400)

    g_row0 = page.locator('.g-row').first
    t_row0 = page.locator('.tree-row').first
    g_box = await g_row0.bounding_box()
    t_box = await t_row0.bounding_box()
    assert abs(g_box['y'] - t_box['y']) < 2, f"Y misalignment: Gantt={g_box['y']} vs Tree={t_box['y']}"
    assert abs(g_box['height'] - 32) < 2, f"Gantt row height not 32: {g_box['height']}"
    assert abs(t_box['height'] - 32) < 2, f"Tree row height not 32: {t_box['height']}"

    # Sync scroll Gantt -> Tree
    g_rows = page.locator('.g-rows')
    tree_vscroll = page.locator('#tree-vscroll')
    await g_rows.evaluate('el => { el.scrollTop = 100; el.dispatchEvent(new Event("scroll")); }')
    await page.wait_for_timeout(150)
    tree_top = await tree_vscroll.evaluate('el => el.scrollTop')
    assert abs(tree_top - 100) < 2, f"Scroll sync Gantt->Tree failed: {tree_top}"

    # Sync scroll Tree -> Gantt
    await tree_vscroll.evaluate('el => { el.scrollTop = 150; el.dispatchEvent(new Event("scroll")); }')
    await page.wait_for_timeout(150)
    gantt_top = await g_rows.evaluate('el => el.scrollTop')
    assert abs(gantt_top - 150) < 2, f"Scroll sync Tree->Gantt failed: {gantt_top}"

    assert_no_critical_errors(page)


@pytest.mark.asyncio
async def test_split_view_simultaneous_sideways_timeline_advancement(page_with_data):
    """In Split view, scrolling down advances the timeline horizontally to reveal Gantt bars."""
    page = page_with_data
    await page.evaluate("""() => {
        const _t0 = Date.now() - 10000;
        const _mk = (i, thr, lvl, dur, cid) => ({
            id: 'n' + i,
            ruleId: 'r1', ruleName: 'Op-' + i,
            elementName: 'Step-' + i, payload: '{}',
            thread: thr,
            timestamp: _t0 + i * 250,
            duration: dur,
            endTimestamp: _t0 + i * 250 + dur,
            behavior: 'push', level: lvl,
            slaBreached: (dur > 2000),
            correlationId: cid || 'trace-1',
            rawLine: 'line ' + i, events: [], visualStyle: {}
        });
        S.trees.main = Array.from({length: 45}, (_, i) => _mk(i, 'main', i % 5 === 0 ? 'ERROR' : 'INFO', 160 + (i % 4) * 80, 'TX-A'));
        UI.render(S.trees, S.threads, S.stats);
        UI.svm('split');
    }""")
    await page.wait_for_timeout(350)

    # 1. At top of split view, verify initial horizontal scroll is 0
    init_state = await page.evaluate("""() => {
        const gRows = document.querySelector('.res-split .sp-pane:first-child .g-rows');
        const gHdr = document.querySelector('.res-split .sp-pane:first-child .g-hdr');
        return {
            scrollLeft: gRows.scrollLeft,
            hdrLeft: gHdr ? gHdr.scrollLeft : 0,
            maxScrollLeft: gRows.scrollWidth - gRows.clientWidth
        };
    }""")
    assert init_state['scrollLeft'] == 0
    assert init_state['hdrLeft'] == 0
    assert init_state['maxScrollLeft'] > 0, "Split view timeline track must have horizontal overflow to glide sideways"

    # 2. Scroll down vertically halfway in Tree pane
    tree_vscroll = page.locator('#tree-vscroll')
    await tree_vscroll.evaluate('el => { el.scrollTop = 450; el.dispatchEvent(new Event("scroll")); }')
    await page.wait_for_timeout(200)

    halfway_state = await page.evaluate("""() => {
        const gRows = document.querySelector('.res-split .sp-pane:first-child .g-rows');
        const gHdr = document.querySelector('.res-split .sp-pane:first-child .g-hdr');
        return {
            scrollTop: gRows.scrollTop,
            scrollLeft: gRows.scrollLeft,
            hdrLeft: gHdr ? gHdr.scrollLeft : 0
        };
    }""")
    assert halfway_state['scrollTop'] == 450
    assert halfway_state['scrollLeft'] > 0, "Timeline should scroll sideways to reveal advancing Gantt bars"
    assert halfway_state['hdrLeft'] == halfway_state['scrollLeft'], "Timeline header must scroll in lockstep"

    # 3. Scroll down further towards bottom
    await tree_vscroll.evaluate('el => { el.scrollTop = 850; el.dispatchEvent(new Event("scroll")); }')
    await page.wait_for_timeout(200)

    bottom_state = await page.evaluate("""() => {
        const gRows = document.querySelector('.res-split .sp-pane:first-child .g-rows');
        const gHdr = document.querySelector('.res-split .sp-pane:first-child .g-hdr');
        return {
            scrollLeft: gRows.scrollLeft,
            hdrLeft: gHdr ? gHdr.scrollLeft : 0
        };
    }""")
    assert bottom_state['scrollLeft'] > halfway_state['scrollLeft'], "Advancing further down must advance timeline further right"
    assert bottom_state['hdrLeft'] == bottom_state['scrollLeft']

    # 4. Scroll back up to top (scrollTop = 0)
    await tree_vscroll.evaluate('el => { el.scrollTop = 0; el.dispatchEvent(new Event("scroll")); }')
    await page.wait_for_timeout(200)

    top_return_state = await page.evaluate("""() => {
        const gRows = document.querySelector('.res-split .sp-pane:first-child .g-rows');
        return {
            scrollLeft: gRows.scrollLeft
        };
    }""")
    assert top_return_state['scrollLeft'] == 0, "Returning to top must glide timeline back to start"

    assert_no_critical_errors(page)


@pytest.mark.asyncio
async def test_split_view_timeline_toolbar_controls(page_with_data):
    """In Split view, timeline toolbar controls (critical toggle, zoom slider, fit, reset) are fully operational."""
    page = page_with_data
    await page.evaluate("() => UI.svm('split')")
    await page.wait_for_timeout(350)

    # 1. Verify toolbar buttons are visible and wired
    crit_chk = page.locator('#gantt-crit-chk')
    zoom_slider = page.locator('#gantt-zoom-slider')
    btn_fit = page.locator('#btn-zoom-fit')
    btn_reset = page.locator('#btn-zoom-reset')
    zoom_val = page.locator('#gantt-zoom-val')

    assert await crit_chk.count() >= 1
    assert await zoom_slider.count() >= 1
    assert await btn_fit.count() >= 1
    assert await btn_reset.count() >= 1

    # 2. Test Critical Path toggle
    assert await page.evaluate("() => S.criticalPathOn") is False
    await page.evaluate("() => document.getElementById('gantt-crit-chk').click()")
    assert await page.evaluate("() => S.criticalPathOn") is True
    assert await page.evaluate("() => document.getElementById('tree-crit-chk').checked") is True

    # Verify dimming applied
    dimmed_count = await page.evaluate("() => document.querySelectorAll('.g-bar.g-trk-dim').length")
    assert dimmed_count > 0, "Non-critical bars must be dimmed when critical toggle is active"

    # Toggle off
    await page.evaluate("() => document.getElementById('gantt-crit-chk').click()")
    assert await page.evaluate("() => S.criticalPathOn") is False
    dimmed_off = await page.evaluate("() => document.querySelectorAll('.g-bar.g-trk-dim').length")
    assert dimmed_off == 0, "Dimming must be removed when critical toggle is off"

    # 3. Test Zoom Slider
    await page.evaluate("() => { const s = document.getElementById('gantt-zoom-slider'); s.value = 2.0; s.dispatchEvent(new Event('input')); }")
    assert await page.evaluate("() => S.ganttZoom") == 2.0
    assert "×2.0" in await zoom_val.first.text_content()

    # 4. Test Fit Button
    await page.evaluate("() => document.getElementById('btn-zoom-fit').click()")
    fit_zoom = await page.evaluate("() => S.ganttZoom")
    assert fit_zoom > 0 and fit_zoom != 2.0, f"Fit button should adjust zoom, got {fit_zoom}"
    scroll_left = await page.evaluate("() => document.querySelector('.res-split .sp-pane:first-child .g-rows').scrollLeft")
    assert scroll_left == 0, "Fit must align scrollLeft to 0"

    # 5. Test Reset Button
    await page.evaluate("() => document.getElementById('btn-zoom-reset').click()")
    assert await page.evaluate("() => S.ganttZoom") == 1.0
    assert "×1.0" in await zoom_val.first.text_content()

    assert_no_critical_errors(page)


@pytest.mark.asyncio
async def test_split_view_responsive_column_reveal(page_with_data):
    """In 50/50 split only fitting columns display; dragging responsively reveals additional columns."""
    page = page_with_data
    await page.evaluate("() => UI.svm('split')")
    await page.wait_for_timeout(400)

    # In default 50/50 split, verify no horizontal overflow on Tree
    tree_vscroll = page.locator('#tree-vscroll')
    dims = await tree_vscroll.evaluate('el => ({ scrollWidth: el.scrollWidth, clientWidth: el.clientWidth })')
    assert dims['scrollWidth'] <= dims['clientWidth'], f"Horizontal overflow in 50/50 split: {dims}"

    # Drag splitter to widen right pane
    hdl = page.locator('#sp-hdl')
    hdl_box = await hdl.bounding_box()
    await page.mouse.move(hdl_box['x'] + hdl_box['width'] / 2, hdl_box['y'] + 100)
    await page.mouse.down()
    await page.mouse.move(360, hdl_box['y'] + 100)
    await page.mouse.up()
    await page.wait_for_timeout(300)

    ts_hdr = page.locator('.tree-th-ts')
    self_hdr = page.locator('.tree-th-self')
    dur_hdr = page.locator('.tree-th-dur')
    assert await ts_hdr.is_visible()
    assert await self_hdr.is_visible()
    assert await dur_hdr.is_visible()

    # Double click to reset to 50%
    await hdl.dblclick()
    await page.wait_for_timeout(300)
    assert await page.evaluate('S.splitRatio') == 50
@pytest.mark.asyncio
async def test_gantt_view_active_tab(page_with_data):
    """After switching to gantt, the .vt[data-v=gantt] must have .active class."""
    page = page_with_data
    await page.evaluate("() => UI.svm('gantt')")
    await page.wait_for_timeout(300)
    active = page.locator('.vt.active')
    tab_v = await active.evaluate("el => el.dataset.v")
    assert tab_v == 'gantt', f'Expected active tab gantt, got {tab_v}'
@pytest.mark.asyncio
async def test_no_errors_during_view_transitions(page_with_data):
    """No critical JS errors should occur during rapid view mode changes."""
    page = page_with_data
    for view in ['gantt', 'tree', 'stats', 'cfg', 'hlp', 'gantt']:
        await page.evaluate(f"() => UI.svm('{view}')")
        await page.wait_for_timeout(150)
    assert_no_critical_errors(page)
@pytest.mark.asyncio
async def test_command_palette_execution_and_recent_history(page_with_data):
    """Command Palette opens on shortcut, filters, navigates on Enter, and records Recent history."""
    page = page_with_data
    palette = page.locator('#cmd-palette')
    assert not await palette.is_visible(), 'Command Palette should be hidden on load'

    # Open palette
    await page.keyboard.press('Control+k')
    await expect(palette).to_be_visible(timeout=3000)

    # Input focused
    focused = await page.evaluate("() => document.activeElement.id === 'cmd-input'")
    assert focused, '#cmd-input should be focused when palette opens'

    # Filter actions
    await page.locator('#cmd-input').fill('stats')
    active_item = page.locator('.cmd-item.cmd-active')
    await expect(active_item).to_be_visible(timeout=2000)
    item_text = await active_item.locator('.cmd-item-name').text_content()
    assert 'Stats' in item_text, f'Expected Stats at top of results, got: {item_text}'

    # Navigate on Enter
    await page.keyboard.press('Enter')
    await expect(palette).not_to_be_visible(timeout=2000)

    active_tab = page.locator('.vt.active')
    tab_v = await active_tab.evaluate("el => el.dataset.v")
    assert tab_v == 'stats', f'Expected stats view, got {tab_v}'

    # Re-open and verify Recent history
    await page.keyboard.press('Control+k')
    await expect(palette).to_be_visible(timeout=2000)
    first = page.locator('.cmd-item').first
    cat = await first.locator('.cmd-item-cat').text_content()
    name = await first.locator('.cmd-item-name').text_content()
    assert 'Recent' in cat and 'Stats' in name, f'Expected Recent → Stats at top, got cat={cat} name={name}'

    assert_no_critical_errors(page)
@pytest.mark.asyncio
async def test_command_palette_dismissal(page_with_data):
    """Escape key cleanly dismisses the Command Palette."""
    page = page_with_data
    palette = page.locator('#cmd-palette')
    await page.keyboard.press('Control+k')
    await expect(palette).to_be_visible(timeout=3000)

    await page.keyboard.press('Escape')
    await expect(palette).not_to_be_visible(timeout=2000)
    assert_no_critical_errors(page)
@pytest.mark.asyncio
async def test_demo_showcase_data_integrity(blank_page):
    """Demo loads 16 threads with traces, multiline payloads, SLAs, outliers, and sticky notes."""
    page = blank_page
    demo_btn = page.locator('#ob-btn-demo')
    await expect(demo_btn).to_be_visible(timeout=5000)
    await demo_btn.click()
    await expect(page.locator('#ob-ov')).to_be_hidden(timeout=15000)
    await expect(page.locator('#res .res-split')).to_be_visible(timeout=15000)

    # 1. Multi-thread & root trees
    threads_count = await page.evaluate("() => S.threads.length")
    assert threads_count >= 16, f"Expected at least 16 threads, got {threads_count}"
    w1_trees = await page.evaluate("() => S.trees['worker-1']?.length")
    assert w1_trees > 0, "worker-1 tree must have root nodes"

    # 2. Distributed Traces
    traces = await page.evaluate("() => TRACE_EXPLORER.scanTraces()")
    assert len(traces) >= 3, f"Expected at least 3 traces, got {len(traces)}"
    checkout_trace = next((t for t in traces if t.get('id') == 'trace-ord-8921'), None)
    assert checkout_trace is not None, "trace-ord-8921 must exist in demo"
    assert set(checkout_trace.get('threads', [])) == {'worker-1', 'worker-2', 'worker-3'}

    # 3. Multiline Payloads (Class header, formatted JSON, SQL exception with Caused by)
    w1_req_payload = await page.evaluate("""() => {
        const root = S.trees['worker-1'][0];
        const req = root.events.find(e => e.elementName === '/api/checkout');
        return req ? req.payload : null;
    }""")
    assert "class OrderCheckoutRequest {" in w1_req_payload
    assert 'customerId: "cust-9481"' in w1_req_payload

    w2_charge_payload = await page.evaluate("""() => {
        const root = S.trees['worker-2'][0];
        const req = root.events.find(e => e.elementName === '/api/payment/charge');
        return req ? req.payload : null;
    }""")
    assert '"event": "charge.initiated"' in w2_charge_payload

    w2_err_payload = await page.evaluate("""() => {
        const root = S.trees['worker-2'][1];
        function findErr(nodes) {
            for (const n of nodes) {
                if (n.ruleName === 'Error' || n.level === 'ERROR') return n;
                if (n.events?.length) {
                    const found = findErr(n.events);
                    if (found) return found;
                }
            }
            return null;
        }
        const err = findErr([root]);
        return err ? err.payload : null;
    }""")
    assert "java.sql.SQLException: Deadlock detected" in w2_err_payload
    assert "Caused by: com.mysql.cj.exceptions.DeadlockException" in w2_err_payload

    # 4. SLA & Outlier Detection
    sla_count = await page.evaluate("() => S.slaBreachCount")
    outlier_count = await page.evaluate("() => S.outlierCount")
    assert sla_count >= 2, f"Expected at least 2 SLA breaches, got {sla_count}"
    assert outlier_count >= 2, f"Expected at least 2 outliers, got {outlier_count}"
    await expect(page.locator('#hdr-sla')).to_be_visible()
    await expect(page.locator('#hdr-outliers')).to_be_visible()

    # 5. Pre-seeded sticky notes
    ann_keys = await page.evaluate("() => Object.keys(S.annotations || {})")
    assert len(ann_keys) >= 2, f"Expected at least 2 annotations, got {len(ann_keys)}"
    await page.evaluate("() => { UI.sw('worker-2'); UI.svm('tree'); }")
    note_badges = page.locator('.tnt')
    assert await note_badges.count() >= 1

    assert_no_critical_errors(page)
@pytest.mark.asyncio
async def test_demo_execution_tree_and_views_navigation(blank_page):
    """Demo displays all-thread aggregated tree, supports thread scoping, and switches through all 7 views seamlessly."""
    page = blank_page
    demo_btn = page.locator('#ob-btn-demo')
    await expect(demo_btn).to_be_visible(timeout=5000)
    await demo_btn.click()
    await expect(page.locator('#res .res-split')).to_be_visible(timeout=15000)

    # All-thread tree aggregation & metrics check in stats view
    assert await page.evaluate("() => S.activeThr") == 'all'
    await page.evaluate("() => UI.svm('stats')")
    await expect(page.locator('#stats-bar')).to_be_visible(timeout=5000)
    nodes_text = await page.locator('#s-nodes').inner_text()
    total_nodes = int(nodes_text.strip())
    assert total_nodes >= 40
    assert "All Threads" in await page.locator('#vt-active-label').inner_text()

    # Switch to tree view
    await page.evaluate("() => UI.svm('tree')")
    tree_badge = (await page.locator('#tree-badge-count').inner_text()).lower()
    assert "root node" in tree_badge and "all threads" in tree_badge
    visible_roots = await page.evaluate("() => SELECTORS.getActiveTree().length")
    assert visible_roots >= 16

    # Switch to worker-1
    await page.evaluate("() => UI.sw('worker-1')")
    assert await page.locator('#vt-active-label').inner_text() == 'worker-1'
    w1_nodes = await page.evaluate("() => SELECTORS.getActiveTree().length")
    assert w1_nodes == 1
    await page.evaluate("() => UI.svm('stats')")
    w1_total = await page.locator('#s-nodes').inner_text()
    assert int(w1_total) >= 7

    # Restore all threads
    await page.evaluate("() => UI.sw('all')")
    assert int(await page.locator('#s-nodes').inner_text()) == total_nodes

    # Navigate through all views
    views = ['split', 'gantt', 'tree', 'trace', 'stats', 'graph', '3d']
    for vm in views:
        await page.evaluate(f"() => UI.svm('{vm}')")

    assert_no_critical_errors(page)
@pytest.mark.asyncio
async def test_graphify_offline_fallback(blank_page):
    """When D3 CDN is blocked/offline, Graphify gracefully renders native SVG dependency graph and histogram without errors."""
    page = blank_page
    await page.route("**/cdn.jsdelivr.net/**", lambda route: route.abort())

    demo_btn = page.locator('#ob-btn-demo')
    await expect(demo_btn).to_be_visible(timeout=5000)
    await demo_btn.click()
    await expect(page.locator('#res .res-split')).to_be_visible(timeout=15000)

    # Graph tab SVG
    await page.evaluate("() => UI.svm('graph')")
    svg = page.locator('#d3-graph-canvas-container svg')
    await expect(svg).to_be_visible(timeout=5000)
    assert await page.locator('#d3-graph-canvas-container .graph-node').count() > 0

    # Histogram modal offline fallback
    await page.evaluate("""() => {
        GRAPHIFY.showHistogramModal({
            ruleName: 'HTTP Request',
            count: 7,
            p95: 850,
            durations: [50, 120, 150, 200, 310, 420, 850],
            color: '#f0883e'
        });
    }""")
    hist_modal = page.locator('#hist-large-modal')
    await expect(hist_modal).to_be_visible()
    hist_svg = page.locator('#large-hist-chart svg')
    await expect(hist_svg).to_be_visible()
    assert await hist_svg.locator('rect').count() > 0

    await hist_modal.locator('.m-hdr button').click()
    await page.unroute("**/cdn.jsdelivr.net/**")
    assert_no_critical_errors(page)
@pytest.mark.asyncio
async def test_core_forensic_pills_and_hotkeys(page_with_data):
    """Core forensic views group must contain Split, Timeline, Tree, Traces without option symbol badges."""
    page = page_with_data

    core_group = page.locator('.vt-core-group')
    await expect(core_group).to_be_visible()

    # Split
    split_pill = page.locator('.vt-core-group .vt[data-v="split"]')
    await expect(split_pill).to_be_visible()
    tip = (await split_pill.get_attribute('data-tip')) or (await split_pill.get_attribute('title')) or ''
    assert 'Alt+1' in tip or '1' in tip

    # Timeline (gantt)
    timeline_pill = page.locator('.vt-core-group .vt[data-v="gantt"]')
    await expect(timeline_pill).to_be_visible()
    tip = (await timeline_pill.get_attribute('data-tip')) or (await timeline_pill.get_attribute('title')) or ''
    assert 'Alt+2' in tip or '2' in tip

    # Tree
    tree_pill = page.locator('.vt-core-group .vt[data-v="tree"]')
    await expect(tree_pill).to_be_visible()
    tip = (await tree_pill.get_attribute('data-tip')) or (await tree_pill.get_attribute('title')) or ''
    assert 'Alt+3' in tip or '3' in tip

    # Traces
    traces_pill = page.locator('.vt-core-group .vt[data-v="trace"]')
    await expect(traces_pill).to_be_visible()
    tip = (await traces_pill.get_attribute('data-tip')) or (await traces_pill.get_attribute('title')) or ''
    assert 'Alt+4' in tip or '4' in tip

    # Ensure no option symbol badges are rendered in top bar navigation
    hotkeys = page.locator('.vt-core-group .vt-hotkey')
    count = await hotkeys.count()
    assert count == 0, f'Expected 0 .vt-hotkey elements on top bar, found {count}'

    assert_no_critical_errors(page)
@pytest.mark.asyncio
async def test_analysis_dropdown_toggle_and_items(page_with_data):
    """Analysis dropdown button must toggle menu housing Stats, Graph, Query, 3D, Diff."""
    page = page_with_data

    dropdown_btn = page.locator('#btn-analysis')
    await expect(dropdown_btn).to_be_visible()

    menu = page.locator('#analysis-menu')
    # Initially closed
    assert not await menu.is_visible()

    # Click to open
    await dropdown_btn.click()
    await expect(menu).to_be_visible()

    # Verify menu items exist
    stats_item = menu.locator('.vt[data-v="stats"]')
    graph_item = menu.locator('.vt[data-v="graph"]')
    query_item = menu.locator('.vt[data-v="query"]')
    three_d_item = menu.locator('.vt[data-v="3d"]')

    await expect(stats_item).to_be_visible()
    await expect(graph_item).to_be_visible()
    await expect(query_item).to_be_visible()
    await expect(three_d_item).to_be_visible()

    # Selecting Stats switches view and updates dropdown state
    await stats_item.click()
    await page.wait_for_timeout(300)

    # Menu closes on selection
    assert not await menu.is_visible()

    # Active view is stats
    active_tab = page.locator('.vt.active')
    tab_v = await active_tab.evaluate("el => el.dataset.v")
    assert tab_v == 'stats', f'Expected active view stats, got {tab_v}'

    # Button indicates active analysis mode
    has_active = await dropdown_btn.evaluate("el => el.classList.contains('has-active')")
    assert has_active, 'Expected #btn-analysis to have has-active class'

    btn_text = await dropdown_btn.locator('.analysis-btn-text').text_content()
    assert 'Stats' in btn_text, f'Expected Stats in button text, got {btn_text}'

    # Ensure no duplicate inner box or border: button has transparent background and zero border width
    btn_styles = await dropdown_btn.evaluate("""el => {
        const style = window.getComputedStyle(el);
        return {
            bg: style.backgroundColor,
            borderWidth: style.borderWidth
        };
    }""")
    assert btn_styles['borderWidth'] == '0px', f"Expected zero border width (no inner box), got {btn_styles['borderWidth']}"
    assert btn_styles['bg'] in ('rgba(0, 0, 0, 0)', 'transparent'), f"Expected transparent background, got {btn_styles['bg']}"

    assert_no_critical_errors(page)
@pytest.mark.asyncio
async def test_macos_toolbar_utility_icons(page_with_data):
    """Settings (⚙) and Help (?) must be compact toolbar icon buttons in header utility group."""
    page = page_with_data

    util_group = page.locator('.hdr-util-group')
    await expect(util_group).to_be_visible()

    cfg_btn = page.locator('#btn-hdr-cfg')
    hlp_btn = page.locator('#btn-hdr-hlp')

    await expect(cfg_btn).to_be_visible()
    await expect(hlp_btn).to_be_visible()

    # Check compact dimensions (approx 28px)
    cfg_box = await cfg_btn.bounding_box()
    assert cfg_box is not None
    assert 24 <= cfg_box['width'] <= 34, f'Expected ~28px width, got {cfg_box["width"]}'
    assert 24 <= cfg_box['height'] <= 34, f'Expected ~28px height, got {cfg_box["height"]}'

    # Clicking Settings opens #p-cfg
    await cfg_btn.click()
    await page.wait_for_timeout(300)
    await expect(page.locator('#p-cfg')).to_be_visible()

    # Clicking Help opens #p-hlp
    await hlp_btn.click()
    await page.wait_for_timeout(300)
    await expect(page.locator('#p-hlp')).to_be_visible()

    assert_no_critical_errors(page)
@pytest.mark.asyncio
async def test_keyboard_shortcuts_alt_1_to_4(page_with_data):
    """Cross-platform keyboard shortcuts must cleanly switch views via Alt+keys, direct number keys, and Mac Option keys."""
    page = page_with_data

    # Alt+1 -> Split
    await page.keyboard.press('Alt+1')
    await page.wait_for_timeout(200)
    mode = await page.evaluate("() => S.viewMode")
    assert mode == 'split', f'Expected split mode on Alt+1, got {mode}'

    # Alt+2 -> Timeline (gantt)
    await page.keyboard.press('Alt+2')
    await page.wait_for_timeout(200)
    mode = await page.evaluate("() => S.viewMode")
    assert mode == 'gantt', f'Expected gantt mode on Alt+2, got {mode}'

    # Alt+3 -> Tree
    await page.keyboard.press('Alt+3')
    await page.wait_for_timeout(200)
    mode = await page.evaluate("() => S.viewMode")
    assert mode == 'tree', f'Expected tree mode on Alt+3, got {mode}'

    # Alt+4 -> Traces
    await page.keyboard.press('Alt+4')
    await page.wait_for_timeout(200)
    mode = await page.evaluate("() => S.viewMode")
    assert mode == 'trace', f'Expected trace mode on Alt+4, got {mode}'

    # Direct number keys (when not in an input)
    await page.keyboard.press('1')
    await page.wait_for_timeout(200)
    assert await page.evaluate("() => S.viewMode") == 'split'

    await page.keyboard.press('2')
    await page.wait_for_timeout(200)
    assert await page.evaluate("() => S.viewMode") == 'gantt'

    await page.keyboard.press('3')
    await page.wait_for_timeout(200)
    assert await page.evaluate("() => S.viewMode") == 'tree'

    await page.keyboard.press('4')
    await page.wait_for_timeout(200)
    assert await page.evaluate("() => S.viewMode") == 'trace'

    # Mac Option key simulation (Option+1 emits '¡', Option+2 emits '™')
    await page.evaluate("""() => {
        document.dispatchEvent(new KeyboardEvent('keydown', { key: '¡', code: 'Digit1', altKey: true, bubbles: true }));
    }""")
    await page.wait_for_timeout(200)
    assert await page.evaluate("() => S.viewMode") == 'split'

    await page.evaluate("""() => {
        document.dispatchEvent(new KeyboardEvent('keydown', { key: '™', code: 'Digit2', altKey: true, bubbles: true }));
    }""")
    await page.wait_for_timeout(200)
    assert await page.evaluate("() => S.viewMode") == 'gantt'

    # Verify Help & Documentation contains shortcuts section
    hlp_btn = page.locator('#btn-hdr-hlp')
    await hlp_btn.click()
    await page.wait_for_timeout(300)

    # Click shortcuts tab in Help
    shortcuts_tab = page.locator('.hlp-tab[data-hlp="shortcuts"]')
    await expect(shortcuts_tab).to_be_visible()
    await shortcuts_tab.click()
    await page.wait_for_timeout(200)

    hlp_shortcuts = page.locator('#hlp-shortcuts')
    await expect(hlp_shortcuts).to_be_visible()
    content = await hlp_shortcuts.text_content()
    assert 'Split view' in content
    assert 'Timeline view' in content
    assert 'Tree view' in content
    assert 'Traces view' in content
    assert 'Focus Mode' in content or 'focus mode' in content.lower()

    assert_no_critical_errors(page)


@pytest.mark.asyncio
async def test_stat_cards_exclusive_to_stats_view(page_with_data):
    """Stat cards (#stats-bar and #res-summary-cards) must only appear in Stats view, not across other views."""
    page = page_with_data
    for vm in ['split', 'gantt', 'tree', 'trace', 'graph']:
        await page.evaluate(f"() => UI.svm('{vm}')")
        await page.wait_for_timeout(100)
        assert not await page.evaluate("() => !!document.getElementById('stats-bar')"), f"#stats-bar should not be in {vm}"
        assert not await page.evaluate("() => !!document.getElementById('res-summary-cards')"), f"#res-summary-cards should not be in {vm}"

    # Stats view must show both
    await page.evaluate("() => UI.svm('stats')")
    await page.wait_for_timeout(200)
    await expect(page.locator('#stats-bar')).to_be_visible()
    await expect(page.locator('#res-summary-cards')).to_be_visible()
    assert_no_critical_errors(page)


@pytest.mark.asyncio
async def test_stat_cards_reappear_when_returning_from_graph(page_with_data):
    """Switching from Graph view back to Stats view must reliably re-render stat cards without disappearing."""
    page = page_with_data
    # 1. Start in stats view
    await page.evaluate("() => UI.svm('stats')")
    await page.wait_for_timeout(200)
    await expect(page.locator('#stats-bar')).to_be_visible()

    # 2. Go to graph view
    await page.evaluate("() => UI.svm('graph')")
    await page.wait_for_timeout(200)
    assert not await page.evaluate("() => !!document.getElementById('stats-bar')")

    # 3. Return to stats view
    await page.evaluate("() => UI.svm('stats')")
    await page.wait_for_timeout(200)
    await expect(page.locator('#stats-bar')).to_be_visible()
    await expect(page.locator('#res-summary-cards')).to_be_visible()
    assert_no_critical_errors(page)


async def test_comprehensive_in_app_help_and_documentation_system(page_with_data):
    """Test full in-app help system: 7 tabs, field reference, view explanations, rules engine, captures, LQL, shortcuts, and instant search filter."""
    page = page_with_data

    # 1. Open Help via header button
    hlp_btn = page.locator('#btn-hdr-hlp')
    await expect(hlp_btn).to_be_visible()
    await hlp_btn.click()
    await page.wait_for_timeout(300)
    await expect(page.locator('#p-hlp')).to_be_visible()

    # 2. Check all 7 tabs exist
    tabs = page.locator('.hlp-tab')
    assert await tabs.count() == 7
    tab_keys = await tabs.evaluate_all("els => els.map(e => e.dataset.hlp)")
    assert tab_keys == ['guide', 'fields', 'views', 'rules', 'capture', 'lql', 'shortcuts']

    # 3. Verify Guide & Architecture content
    await page.click('.hlp-tab[data-hlp="guide"]')
    await expect(page.locator('#hlp-guide')).to_be_visible()
    guide_text = await page.locator('#hlp-guide').text_content()
    assert 'Web Worker' in guide_text
    assert 'IndexedDB' in guide_text
    assert 'Hotspot Badges' in guide_text
    await expect(page.locator('#btn-dl-log')).to_be_visible()

    # 4. Verify Screen & Field Reference content
    await page.click('.hlp-tab[data-hlp="fields"]')
    await expect(page.locator('#hlp-fields')).to_be_visible()
    fields_text = await page.locator('#hlp-fields').text_content()
    assert 'Global Top Header' in fields_text
    assert 'Drop Zone / Upload' in fields_text
    assert 'Critical Path' in fields_text
    assert 'Rule Editor Modal Form' in fields_text
    assert 'Event Inspector Drawer' in fields_text
    assert 'Settings & Preferences' in fields_text

    # 5. Verify Views & Visualizers content
    await page.click('.hlp-tab[data-hlp="views"]')
    await expect(page.locator('#hlp-views')).to_be_visible()
    views_text = await page.locator('#hlp-views').text_content()
    assert 'Split View' in views_text
    assert 'Timeline / Waterfall View' in views_text
    assert 'Execution Tree View' in views_text
    assert 'Trace Explorer' in views_text
    assert 'Stats Dashboard' in views_text
    assert '3D Telemetry Landscape' in views_text

    # 6. Verify Rules & Stack Engine content
    await page.click('.hlp-tab[data-hlp="rules"]')
    await expect(page.locator('#hlp-rules')).to_be_visible()
    rules_text = await page.locator('#hlp-rules').text_content()
    assert 'push' in rules_text
    assert 'pop' in rules_text
    assert 'inline' in rules_text
    assert 'swap' in rules_text
    assert 'popAll' in rules_text
    assert 'Unparsed Lines Analyzer' in rules_text

    # 7. Verify Capture Groups content
    await page.click('.hlp-tab[data-hlp="capture"]')
    await expect(page.locator('#hlp-capture')).to_be_visible()
    capture_text = await page.locator('#hlp-capture').text_content()
    for field in ['timestamp', 'thread', 'elementName', 'payload', 'correlationId', 'duration', 'service', 'statusCode', 'spanId']:
        assert field in capture_text

    # 8. Verify LQL Query Cookbook content & click-to-run buttons
    await page.click('.hlp-tab[data-hlp="lql"]')
    await expect(page.locator('#hlp-lql')).to_be_visible()
    lql_examples = page.locator('#hlp-lql .lql-ex[data-lql]')
    assert await lql_examples.count() >= 8

    # 9. Test search filter functionality
    filter_inp = page.locator('#hlp-filter')
    await expect(filter_inp).to_be_visible()
    await filter_inp.fill('outlier')
    await page.wait_for_timeout(200)

    # Anomaly/outlier row should be visible, others hidden
    visible_cards = await page.locator('#hlp-lql .hlp-card').evaluate_all("els => els.filter(e => e.style.display !== 'none').length")
    assert visible_cards >= 1

    # Clear filter
    await filter_inp.fill('')
    await page.wait_for_timeout(100)

    # 10. Check HTIP integration
    htip_sla = await page.evaluate("() => HTIP.TIPS.duration && HTIP.TIPS.service && HTIP.TIPS.critical_path ? true : false")
    assert htip_sla is True

    assert_no_critical_errors(page)


@pytest.mark.asyncio
async def test_hero_onboarding_and_open_log_user_journey(blank_page):
    """
    Verify the streamlined user journey when starting on hero landing:
    1. Initial default viewMode is 'split', not 'cfg' (settings).
    2. Skipping onboarding reveals empty dropzone hero (#emp), not settings page.
    3. Quickstart text correctly guides users to drop/select log file.
    4. #fi-log accepts modern formats (.log, .txt, .out, .gz, .jsonl, .csv, .trace, text/*).
    5. Command palette registers Open Log File with ⌘O shortcut hint.
    6. Cmd+O / Ctrl+O keyboard shortcut triggers UI.chooseAndParseLog.
    """
    page = blank_page

    # 1. Initial default viewMode must be 'split'
    view_mode = await page.evaluate("() => S.viewMode")
    assert view_mode == 'split', f"Expected default viewMode to be 'split', got '{view_mode}'"

    # 2. Verify onboarding copy & primary actions
    onboarding_text = await page.locator('#ob-ov').text_content()
    assert "Local Log Timeline" in onboarding_text
    assert "Try Demo" in onboarding_text
    assert "Open Log File" in onboarding_text

    # 3. Skipping onboarding reveals #emp (empty state dropzone), not settings
    skip_btn = page.locator('#ob-skip')
    await skip_btn.click()
    await page.wait_for_timeout(300)
    await expect(page.locator('#emp')).to_be_visible()
    assert await page.locator('#emp-drop-zone').is_visible()

    # 4. Check accept attribute on #fi-log and #fi-log2
    fi_log_accept = await page.locator('#fi-log').get_attribute('accept')
    assert '.jsonl' in fi_log_accept and '.csv' in fi_log_accept and '.trace' in fi_log_accept

    # 5. Open command palette and verify Open Log File command
    await page.keyboard.press('Control+k')
    await expect(page.locator('#cmd-palette')).to_be_visible(timeout=3000)
    await page.locator('#cmd-input').fill('open log')
    await page.wait_for_timeout(200)
    open_item = page.locator('.cmd-item', has_text='Open Log File')
    await expect(open_item).to_be_visible()
    hint_text = await open_item.locator('.cmd-item-hint').text_content()
    assert '⌘O' in hint_text or 'Ctrl+O' in hint_text or 'O' in hint_text
    await page.keyboard.press('Escape')
    await expect(page.locator('#cmd-palette')).not_to_be_visible(timeout=2000)

    # 6. Verify Ctrl+O keyboard shortcut triggers UI.chooseAndParseLog
    await page.evaluate("""() => {
        window.__chooseAndParseLogCalled = false;
        UI.chooseAndParseLog = () => {
            window.__chooseAndParseLogCalled = true;
        };
    }""")
    await page.keyboard.press('Control+o')
    await page.wait_for_timeout(200)
    called = await page.evaluate("() => window.__chooseAndParseLogCalled")
    assert called is True, "Expected Control+o to trigger UI.chooseAndParseLog"

    assert_no_critical_errors(page)


@pytest.mark.asyncio
async def test_dropdown_menus_no_child_clip_or_overlap(page_with_data):
    """Ensure open dropdowns, menus, and header controls have zero sibling overlap or child vertical clipping."""
    page = page_with_data
    scan_js = """(sel) => {
        const root = document.querySelector(sel);
        if (!root) return { sel, missing: true, clips: [], overlaps: [] };
        const items = [...root.querySelectorAll('a,button,.analysis-item,.exp-mi,.ctx-mi,.cmd-item,.hdr-overflow-item,.vt,.th-swatch')]
            .filter(e => {
                const s = getComputedStyle(e);
                return s.display !== 'none' && s.visibility !== 'hidden' && e.getBoundingClientRect().height > 0;
            });
        const clips = [];
        for (const it of items) {
            const ir = it.getBoundingClientRect();
            for (const ch of it.querySelectorAll('*')) {
                if (getComputedStyle(ch).display === 'none') continue;
                const cr = ch.getBoundingClientRect();
                if (cr.width === 0 || cr.height === 0) continue;
                if (cr.top < ir.top - 1.5 || cr.bottom > ir.bottom + 1.5) {
                    clips.push({ item: it.textContent.trim().slice(0, 24), itemH: Math.round(ir.height), childH: Math.round(cr.height) });
                    break;
                }
            }
        }
        const overlaps = [];
        for (let i = 0; i < items.length; i++) {
            const a = items[i], ar = a.getBoundingClientRect();
            for (let j = i + 1; j < items.length; j++) {
                const b = items[j];
                if (a.contains(b) || b.contains(a)) continue;
                const br = b.getBoundingClientRect();
                const ox = Math.min(ar.right, br.right) - Math.max(ar.left, br.left);
                const oy = Math.min(ar.bottom, br.bottom) - Math.max(ar.top, br.top);
                if (ox > 1.5 && oy > 1.5) {
                    overlaps.push({ a: a.textContent.trim().slice(0, 18), b: b.textContent.trim().slice(0, 18), ox: Math.round(ox), oy: Math.round(oy) });
                }
            }
        }
        return { sel, clips, overlaps, scrollH: root.scrollHeight, clientH: root.clientHeight };
    }"""

    for theme in ('midnight', 'ivory'):
        await page.evaluate(f"() => Theme.apply('{theme}', false)")
        await page.click('#btn-analysis')
        await page.wait_for_timeout(120)
        res = await page.evaluate(scan_js, '#analysis-menu')
        assert not res['clips'] and not res['overlaps'], f"Analysis menu ({theme}) clip/overlap: {res}"
        await page.click('#btn-analysis')

        res_hdr = await page.evaluate(scan_js, 'header.hdr')
        assert not res_hdr['clips'] and not res_hdr['overlaps'], f"Header ({theme}) clip/overlap: {res_hdr}"
        util_clip = await page.evaluate("() => { const u = document.querySelector('.hdr-util-group'); return u ? u.scrollHeight - u.clientHeight : 0; }")
        assert util_clip <= 2, f"hdr-util-group vertically clips children by {util_clip}px in {theme}"

    await page.click('#btn-exp-menu')
    await page.wait_for_timeout(100)
    res_exp = await page.evaluate(scan_js, '#exp-menu')
    assert not res_exp['clips'] and not res_exp['overlaps'], f"Export menu clip/overlap: {res_exp}"
    await page.keyboard.press('Escape')

    await page.click('#btn-theme')
    await page.wait_for_timeout(100)
    res_th = await page.evaluate(scan_js, '#theme-picker-menu')
    assert not res_th['clips'] and not res_th['overlaps'], f"Theme menu clip/overlap: {res_th}"
    await page.keyboard.press('Escape')

    await page.set_viewport_size({'width': 375, 'height': 812})
    await page.wait_for_timeout(150)
    await page.click('#hdr-more-btn')
    await page.wait_for_timeout(100)
    res_mob = await page.evaluate(scan_js, '#hdr-overflow-menu')
    assert not res_mob['clips'] and not res_mob['overlaps'], f"Mobile overflow menu clip/overlap: {res_mob}"
    await page.keyboard.press('Escape')

    assert_no_critical_errors(page)


