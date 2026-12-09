"""ADS-B range rings step out from the observer at an even interval per range choice."""

from __future__ import annotations

import pytest

from .test_pages_load import INIT_SCRIPT

EXPECTED = {
    "50": ["12.5 nm", "25 nm", "37.5 nm", "50 nm"],
    "75": ["12.5 nm", "25 nm", "37.5 nm", "50 nm", "62.5 nm", "75 nm"],
    "100": ["25 nm", "50 nm", "75 nm", "100 nm"],
    "200": ["50 nm", "100 nm", "150 nm", "200 nm"],
    "300": ["75 nm", "150 nm", "225 nm", "300 nm"],
}


@pytest.fixture(scope="module")
def page(browser, base_url):
    context = browser.new_context(viewport={"width": 1600, "height": 1000})
    context.add_init_script(INIT_SCRIPT % "dark")
    context.route("**/*", lambda r: r.continue_() if r.request.url.startswith(base_url) else r.abort())
    page = context.new_page()
    page.errors = []
    page.on("pageerror", lambda err: page.errors.append(str(err)))
    page.goto(base_url + "/adsb/dashboard", wait_until="domcontentloaded")
    page.wait_for_function("window.radarMap && typeof drawRangeRings === 'function'")
    yield page
    context.close()


def _ring_labels(page):
    return page.evaluate("""() => [...document.querySelectorAll('#radarMap .range-label')]
        .map(el => el.textContent.trim())""")


@pytest.mark.parametrize("value", list(EXPECTED))
def test_range_choice_sets_ring_steps(page, value):
    page.select_option("#rangeSelect", value)
    assert _ring_labels(page) == EXPECTED[value]
    assert page.errors == []


def test_rings_toggle_off_removes_them(page):
    page.select_option("#rangeSelect", "75")
    page.uncheck("#showRangeRings")
    assert _ring_labels(page) == []
    page.check("#showRangeRings")
    assert _ring_labels(page) == EXPECTED["75"]



def _revisit(page, base_url):
    # A fresh visit (not a reload) so the browser cannot restore the form itself
    page.goto(base_url + "/adsb/dashboard", wait_until="domcontentloaded")
    page.wait_for_function("window.radarMap && typeof drawRangeRings === 'function'")
    page.evaluate("drawRangeRings()")  # rings are drawn once the observer fix arrives


def test_range_choice_survives_revisit(page, base_url):
    page.select_option("#rangeSelect", "75")
    _revisit(page, base_url)
    assert page.input_value("#rangeSelect") == "75"
    assert _ring_labels(page) == EXPECTED["75"]
    assert page.errors == []


def test_unknown_saved_range_falls_back_to_default(page, base_url):
    page.evaluate("localStorage.setItem('adsb.range', '9999')")
    _revisit(page, base_url)
    assert page.input_value("#rangeSelect") == "50"
    assert _ring_labels(page) == EXPECTED["50"]
    assert page.errors == []
