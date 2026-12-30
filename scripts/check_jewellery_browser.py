"""Authenticated desktop and mobile counter journeys on a disposable Django test DB."""

from django.contrib.auth import get_user_model
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.test import override_settings
from playwright.sync_api import sync_playwright
from pathlib import Path
import uuid
from apps.orgs.models import Company, Membership, Role
from apps.tenancy.context import workspace_context
from apps.tenant_apps.jewellery.tests import enable
from apps.tenant_apps.party.models import Party
from scripts.browser_fixtures import bootstrap_assets


@override_settings(
    SESSION_COOKIE_SECURE=False,
    CSRF_COOKIE_SECURE=False,
    SIMPLE_BUSINESS_EXCHANGE_ENABLED=True,
    CURRENT_STATE_LENDING_ENABLED=False,
)
class CounterBrowser(StaticLiveServerTestCase):
    def test_counter(self):
        actor = get_user_model().objects.create_user(username="counter-browser")
        w = Company.objects.create(
            name="Sample Jewellers", owner=actor, creator=actor, schema_name="jcounter"
        )
        Membership.objects.create(
            user=actor, company=w, role=Role.objects.get_or_create(name="Owner")[0]
        )
        enable(w)
        with workspace_context(w.pk):
            Party.objects.create(display_name="Sample Traders")
        base = self.live_server_url
        root = base + "/w/" + w.slug + "/jewellery/"
        client = self.client
        client.force_login(actor)
        Path("outputs/jewellery").mkdir(parents=True, exist_ok=True)
        assets = bootstrap_assets()
        with sync_playwright() as pw:
            b = pw.chromium.launch()
            page = b.new_page(viewport={"width": 1440, "height": 960})
            page.set_default_timeout(12000)
            page.context.add_cookies(
                [
                    dict(
                        name="sessionid",
                        value=client.cookies["sessionid"].value,
                        url=base,
                    )
                ]
            )
            page.on("pageerror", lambda exc: print(str(exc)[:140]))
            page.on(
                "response",
                lambda r: (
                    print(r.status, r.url[:110])
                    if r.status >= 400 and r.url.startswith(base)
                    else None
                ),
            )
            page.route(
                "**/*",
                lambda route: (
                    route.continue_()
                    if route.request.url.startswith(base + "/")
                    else (
                        route.fulfill(
                            path=assets[route.request.url.split("/")[-1]],
                            headers={"Access-Control-Allow-Origin": "*"},
                        )
                        if route.request.url.split("/")[-1] in assets
                        else route.abort()
                    )
                ),
            )

            def go(url):
                page.goto(root + url, wait_until="domcontentloaded")
                print(page.url[:120], page.title()[:80], flush=True)
                page.locator(".jewels").wait_for()

            def snap(name):
                page.evaluate(
                    "Promise.all(Array.from(document.images, i => i.decode().catch(() => {})))"
                )
                page.screenshot(
                    path="outputs/jewellery/" + name + ".png", full_page=True
                )

            def fill(name, value):
                page.locator('[name="' + name + '"]:visible').fill(str(value))

            def select(name, value):
                page.locator('select[name="' + name + '"]:visible').select_option(
                    value=str(value)
                )

            def lookup(name):
                return page.locator(f'.jlookup:has([name="{name}"]) [role=combobox]')

            def party():
                search = lookup("party")
                search.fill("Sample")
                page.get_by_role("option").filter(has_text="Sample Traders").wait_for()
                search.press("ArrowDown")
                search.press("Enter")
                assert page.input_value("[name=party]")

            def preview():
                page.locator("#review-button").click()
                page.wait_for_function(
                    "!document.getElementById('save').hidden || document.getElementById('jerror').textContent"
                )
                error = page.locator("#jerror").inner_text()
                if error:
                    print(
                        page.locator("#jentry").evaluate(
                            "el=>Array.from(new FormData(el).keys())"
                        )
                    )
                assert not error, error
                print(page.locator("#review").inner_text()[:380], flush=True)

            def save():
                with page.expect_response(
                    lambda r: r.request.method == "POST" and "/entry/" in r.url
                ) as res:
                    page.locator("#save").click()
                if res.value.status != 200:
                    print(res.value.text()[:200])
                    preview()
                    raise AssertionError("Save failed")
                page.wait_for_url("**/document/*/")

            with override_settings(
                CURRENT_STATE_LENDING_ENABLED=True,
                CURRENT_STATE_LENDING_WORKSPACE_SLUGS=[w.slug],
            ):
                go("")
                menu = page.locator(".workspace-primary-nav:visible")
                assert menu.locator(":scope > a").all_inner_texts()[:4] == [
                    "Home",
                    "Jewellery",
                    "Loans",
                    "Parties",
                ]
                menu.get_by_role("link", name="Loans", exact=True).click()
                page.get_by_role("heading", name="Loans", exact=True).wait_for()
                menu.get_by_role("link", name="Parties", exact=True).click()
                page.get_by_role("link", name="Sample Traders", exact=True).click()
                page.get_by_role("link", name="Party statement", exact=True).click()
                page.wait_for_function("document.querySelector('[name=party]')?.value")
                assert "Sample Traders" in lookup("party").input_value()
                assert "Sample Traders" in page.locator(".jscope a").inner_text()
                page.set_viewport_size({"width": 390, "height": 844})
                page.get_by_role("button", name="Open Workspace navigation").click()
                menu.get_by_role("link", name="Loans", exact=True).click()
                page.get_by_role("heading", name="Loans", exact=True).wait_for()
                page.set_viewport_size({"width": 1440, "height": 960})
            go("")
            snap("overview")
            from apps.tenant_apps.jewellery.opening import excel

            go("entry/cutover/")
            workbook = excel(
                "Opening",
                [
                    "kind",
                    "source",
                    "owner",
                    "custody",
                    "metal",
                    "description",
                    "verified",
                ],
                [["stock", "S1", "ours", "here", "gold", "Ring", "yes"]],
            )
            page.locator("input[type=file]").set_input_files(
                dict(
                    name="opening.xlsx",
                    mimeType=workbook["Content-Type"],
                    buffer=workbook.content,
                )
            )
            preview()
            snap("opening")
            save()
            go("")
            assert not page.get_by_text("Opening position", exact=True).count()
            go("entry/sale/")
            party()
            lookup("item1_stock").fill("Ring")
            page.get_by_role("option").filter(has_text="Ring").first.click()
            fill("item1_amount", 60000)
            page.get_by_text("Old gold exchange", exact=True).click()
            fill("old_gross", "10")
            fill("old_deduction", "0.5")
            fill("old_purity", "750")
            select("old_basis", "fine")
            fill("old_rate", 7500)
            preview()
            snap("exchange")
            save()
            go("report/old/")
            assert "53437.5" in page.locator(".jewels").inner_text()
            go("entry/purchase/")
            party()
            tag = "BR-" + uuid.uuid4().hex[:6]
            fill("item1_description", "916 Coin")
            fill("item1_tag", tag)
            fill("item1_net", "8")
            fill("item1_purity", "916")
            select("item1_method", "touch")
            fill("item1_touch", "93")
            preview()
            snap("purchase")
            save()
            page.get_by_text("Correct stock", exact=True).first.click()
            fill("description", "916 Coin 8 g")
            preview()
            snap("correction")
            save()
            page.set_viewport_size({"width": 390, "height": 844})
            go("report/stock/")
            search = page.locator("#register-query")
            all_stock = page.locator(".jactions").count()
            search.fill("no-match-" + tag)
            page.get_by_text("No matching records").wait_for()
            search.fill(tag)
            page.locator(".jactions .jtoggle").wait_for()
            assert search.evaluate("el => el === document.activeElement")
            assert tag in page.url
            assert tag in page.get_by_text("Download Excel").get_attribute("href")
            page.locator(".jactions .jtoggle").click()
            assert tag in page.locator(".jregister").inner_text()
            search.clear()
            page.wait_for_function("tag => !location.search.includes(tag)", arg=tag)
            assert page.locator(".jactions").count() == all_stock
            go("entry/sale/")
            party()
            lookup("item1_stock").fill(tag)
            lookup("item1_stock").press("Enter")
            page.wait_for_function("document.querySelector('[name=item1_stock]').value")
            assert tag in lookup("item1_stock").input_value()
            select("item1_method", "grade")
            fill("item1_grade", "916")
            fill("item1_rate", "6500")
            fill("item1_va", "10")
            page.get_by_text("Charges and adjustment", exact=True).click()
            fill("item1_hallmark", 50)
            preview()
            assert "57250" in page.locator("#review").inner_text()
            snap("mobile-sale")
            save()
            page.get_by_text("Issue and preserve slip").click()
            page.get_by_text("Print saved copy").wait_for()
            slip = page.locator(".jewels article").inner_text()
            assert "Hallmark ₹50" in slip and "8.8 g chargeable" in slip
            assert "additional False" not in slip
            snap("slip")
            go("")
            snap("mobile")
            page.set_viewport_size({"width": 1280, "height": 900})
            go("entry/fix/")
            party()
            select("basis", "fine")
            fill("rate", "7500")
            fill("qty", "2")
            page.locator("#matches-target [role=option]").first.wait_for(
                state="attached"
            )
            preview()
            assert "15000" in page.locator("#review").inner_text()
            save()
            go("entry/pay/")
            party()
            page.locator("#matches-cash_target [role=option]").first.wait_for(
                state="attached"
            )
            assert "gold" not in page.locator("#matches-cash_target").text_content()
            page.locator("#review-button").click()
            page.locator("#jerror:not(:empty)").wait_for()
            assert "Enter a money amount" in page.locator("#jerror").inner_text()
            assert page.locator("#jerror:focus").count()
            fill("cash_qty", 5000)
            target = lookup("cash_target")
            target.fill("missing-reference")
            page.locator("#review-button").click()
            assert page.locator("#save").is_hidden()
            assert target.evaluate("el => el === document.activeElement")
            target.fill("")
            page.locator("#matches-cash_target [role=option]").first.wait_for(
                state="attached"
            )
            preview()
            save()
            page.get_by_role("link", name="Correct settlement").click()
            fill("qty", 4500)
            fill("note", "Verified transfer amount")
            preview()
            assert "5000 → 4500" in page.locator("#review").inner_text()
            assert "Outstanding ₹10000 → ₹10500" in page.locator("#review").inner_text()
            snap("payment-review")
            save()
            page.locator('.jewels a[href*="/report/statement/?party="]').click()
            page.get_by_text("View bills and due dates").wait_for()
            snap("party-dues")
            page.get_by_text("View bills and due dates").click()
            page.locator(".jregister").wait_for()
            assert "10500" in page.locator(".jregister").inner_text()
            go("report/exposure/")
            page.get_by_role(
                "heading", name="Net metal position · fine grams"
            ).wait_for()
            snap("metal-position")
            page.set_viewport_size({"width": 390, "height": 844})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert page.locator(".jewels .table-responsive").first.evaluate(
                "el => el.scrollWidth <= el.clientWidth"
            )
            snap("metal-position-mobile")
            page.set_viewport_size({"width": 1280, "height": 900})
            go("entry/inward/")
            party()
            fill("item1_description", "Bangles")
            select("item1_tracking", "lot")
            fill("item1_pieces", 10)
            preview()
            save()
            approval = page.url
            page.get_by_text("Accept and bill", exact=True).first.click()
            fill("item1_pieces", 6)
            fill("item1_amount", 6000)
            preview()
            save()
            go("report/pending/")
            assert "Bangles" in page.locator(".jewels").inner_text()
            assert page.locator(".jregister").evaluate(
                "el => el.querySelector('.jactions a').getBoundingClientRect().right <= el.getBoundingClientRect().right"
            )
            snap("pending")
            page.set_viewport_size({"width": 390, "height": 844})
            assert page.locator(".jregister").evaluate(
                "el => el.scrollWidth <= el.clientWidth"
            )
            assert page.locator(".jactions").first.is_visible()
            page.set_viewport_size({"width": 1280, "height": 900})
            # Without the deferred handler, a native POST would replace the form with JSON.
            page.route("**/js/jewellery.js*", lambda route: route.abort(), times=1)
            go("entry/count/")
            assert page.locator("#review-button").is_disabled()
            assert page.locator("#review-loading").is_visible()
            go("entry/count/")
            assert page.locator("#review-button").is_enabled()
            assert not page.locator("#review-loading").count()
            preview()
            save()
            page.get_by_text("Record observations", exact=True).click()
            page.locator("tr").filter(has_text="Bangles").filter(
                has_text="pieces 4"
            ).get_by_text("Observe", exact=True).click()
            fill("pieces", 4)
            preview()
            save()
            go("")
            snap("overview")
            page.goto(approval, wait_until="domcontentloaded")
            page.get_by_text("Return approval", exact=True).first.click()
            fill("item1_pieces", 3)
            preview()
            save()
            page.goto(
                root + "../data-tools/business-data/", wait_until="domcontentloaded"
            )
            page.get_by_text("Prepare encrypted copy", exact=True).wait_for()
            page.get_by_text("Preview restore", exact=True).wait_for()
            assert not page.locator("button[value=preview]").count()
            snap("owner-copy")
            b.close()
