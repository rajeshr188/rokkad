"""Offline appearance acceptance using real templates and fictional context, no DB.

Run ColorModeLayouts with Django's test settings and requirements-browser installed.
All browser requests are served from repository files or aborted.
"""

import json
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import urlparse

from django import forms
from django.contrib.auth.models import AnonymousUser
from django.contrib.staticfiles import finders
from django.core.paginator import Paginator
from django.template import Context, Engine
from django.test import RequestFactory, SimpleTestCase
from django.utils import translation
from playwright.sync_api import sync_playwright

from scripts.browser_fixtures import bootstrap_assets

OUT = Path("outputs/icons-color-mode-20261027")

CONTRAST = """() => {
  const rgb = value => value.match(/[\\d.]+/g).map(Number);
  const blend = (front, back) => front.slice(0,3).map((v,i)=>v*(front[3]??1)+back[i]*(1-(front[3]??1)));
  const luminance = color => color.map(v=>v/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4)
    .reduce((sum,v,i)=>sum+v*[.2126,.7152,.0722][i],0);
  const selectors = '.color-mode-toggle,.app-eyebrow,.app-heading p,.form-control,.select2-selection__rendered,.app-table th,.app-table td,.badge,.btn-primary,.btn-outline-primary,.btn-outline-secondary,.auth-card-copy,.public-lede,.portal-summary-tile span';
  return [...document.querySelectorAll(selectors)].filter(e=>e.getClientRects().length && !e.disabled).flatMap(e=>{
    const chain = []; for(let p=e;p;p=p.parentElement) chain.unshift(p);
    let background=[255,255,255];
    for(const p of chain) background=blend(rgb(getComputedStyle(p).backgroundColor),background);
    const foreground=blend(rgb(getComputedStyle(e).color),background);
    const values=[luminance(foreground),luminance(background)].sort((a,b)=>a-b);
    const ratio=(values[1]+.05)/(values[0]+.05);
    return ratio<4.5 ? [{text:e.textContent.trim().slice(0,70),classes:e.className,ratio}] : [];
  });
}"""


class SignInForm(forms.Form):
    login = forms.EmailField(label="Email address")
    password = forms.CharField(widget=forms.PasswordInput)


class ColorModeLayouts(SimpleTestCase):
    def render_pages(self):
        workspace = SimpleNamespace(
            id=91, pk=91, name="Example Jewellers", slug="example"
        )
        user = SimpleNamespace(
            is_authenticated=True,
            is_active=True,
            is_superuser=False,
            is_staff=False,
            username="review.owner",
            first_name="Review",
            memberships=SimpleNamespace(all=lambda: []),
        )
        pages = {}
        templates = {
            "public": "pages/home.html",
            "signin": "account/login.html",
            "workspace": "company/workspace_dashboard.html",
            "parties": "party/list.html",
            "loans": "loans/pawn/list.html",
            "rates": "rates/rate_list.html",
            "notifications": "notify_v2/settings.html",
            "subscription": "subscriptions/dashboard.html",
            "invoice": "subscriptions/invoice_detail.html",
            "portal": "party/portal/dashboard.html",
            "management": "base_global.html",
        }
        engine = Engine.get_default()
        for name, template in templates.items():
            request = RequestFactory().get(
                "/w/example/" if name not in {"public", "signin", "management"} else "/"
            )
            request.user = AnonymousUser() if name in {"public", "signin"} else user
            request.workspace = (
                workspace if name not in {"public", "signin", "management"} else None
            )
            request.resolver_match = SimpleNamespace(
                url_name="workspace_slug_dashboard"
            )
            context = {
                "request": request,
                "user": request.user,
                "workspace": workspace,
                "csrf_token": "fictional-layout-csrf",
                "workspace_can_write": True,
                "max_selected_loans": 10,
                "can_create_parties": True,
                "can_manage_whatsapp": True,
                "can_use_counter": True,
                "dashboard_view": "today",
                "dashboard_description": "Your lending counter, records and team in one place.",
                "user_permissions": {
                    "data.view",
                    "data.create",
                    "workspace.settings.manage",
                    "billing.view",
                },
                "form": SignInForm(),
                "page_obj": Paginator([], 20).page(1),
                "invoice": SimpleNamespace(
                    pk=12,
                    id=12,
                    invoice_number="REVIEW-001",
                    status="issued",
                    get_status_display="Issued",
                    subtotal="1000.00",
                    gst_amount="180.00",
                    total_amount="1180.00",
                    billed_plan_name="Fictional plan",
                    billing_contact_name="Example owner",
                    billing_contact_email="owner@example.test",
                ),
                "portal_party_name": "Example customer",
                "portal_active_section": "dashboard",
                "counts": {
                    "event_types": 3,
                    "policies": 2,
                    "templates": 3,
                    "recipients": 1,
                },
            }
            with self.subTest(template=template):
                pages[name] = engine.get_template(template).render(Context(context))
        # Exercise integration surfaces which do not need a business database.
        fixture = engine.from_string(
            """{% extends 'base_global.html' %}
{% block mgmt_content %}<header class="app-heading"><div><div class="app-eyebrow">Workspace overview</div><h1>Good morning, Review</h1><p>A clear view of your lending counter.</p></div><a class="btn btn-primary" href="#"><i class="bi bi-plus-circle" aria-hidden="true"></i> New loan</a></header>
<div class="row g-3 mb-4"><div class="col-md-4"><div class="card card-body"><span class="text-body-secondary">Active loans</span><strong class="fs-2">24</strong><span class="small text-success">Records up to date</span></div></div><div class="col-md-4"><div class="card card-body"><span class="text-body-secondary">Outstanding principal</span><strong class="fs-2">&#8377;4,80,000</strong><span class="small text-body-secondary">Across your active loans</span></div></div><div class="col-md-4"><div class="card card-body"><span class="text-body-secondary">Follow-ups today</span><strong class="fs-2">3</strong><span class="small text-body-secondary">Review before contacting</span></div></div></div>
<section class="card mb-4"><div class="card-header"><h2 class="h5 mb-0">Find a customer</h2></div><div class="card-body"><label class="form-label" for="review-search">Customer name or loan number</label><input class="form-control mb-3" id="review-search" value="Fictional unsaved entry"><label class="form-label" for="review-select">Workspace contact</label><select class="form-select" id="review-select"><option>Example customer</option><option>Another customer</option></select><button class="btn btn-outline-primary mt-3" type="button" data-bs-toggle="modal" data-bs-target="#review-dialog">Review details</button></div></section>
<div class="table-responsive"><table class="table app-table"><thead><tr><th>Customer</th><th>Loan</th><th>Principal</th><th>Status</th></tr></thead><tbody><tr><td>Example customer</td><td>LN-0042</td><td>&#8377;20,000</td><td><span class="badge text-bg-success">Active</span></td></tr><tr><td>Another customer</td><td>LN-0041</td><td>&#8377;15,000</td><td><span class="badge bg-warning text-dark">Review due</span></td></tr></tbody></table></div>
<div class="modal fade" id="review-dialog" tabindex="-1" aria-labelledby="review-title"><div class="modal-dialog"><div class="modal-content"><div class="modal-header"><h2 class="modal-title h5" id="review-title">Review details</h2><button class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button></div><div class="modal-body">Fictional review only. Your entered values stay intact.</div></div></div></div>
{% endblock %}{% block extra_js %}<script>jQuery('#review-select').select2();</script>{% endblock %}"""
        )
        pages["controls"] = fixture.render(Context(context))
        with translation.override("hi"):
            pages["hindi"] = engine.get_template("pages/home.html").render(
                Context(context)
            )
        return pages

    def test_browser(self):
        pages = self.render_pages()
        OUT.mkdir(parents=True, exist_ok=True)
        for name, html in pages.items():
            (OUT / f"{name}.html").write_text(html, encoding="utf-8")
        bootstrap = bootstrap_assets()
        records, errors, external = [], [], []
        with sync_playwright() as pw:
            browser = pw.chromium.launch()

            def respond(route):
                url = urlparse(route.request.url)
                if url.hostname == "appearance.test" and url.path.lstrip("/") in pages:
                    route.fulfill(
                        body=pages[url.path.lstrip("/")], content_type="text/html"
                    )
                elif url.hostname == "appearance.test" and url.path.startswith(
                    "/static/"
                ):
                    found = finders.find(url.path.removeprefix("/static/"))
                    if found:
                        route.fulfill(path=found)
                    else:
                        errors.append(f"Missing local asset: {url.path}")
                        route.abort()
                elif url.path.rsplit("/", 1)[-1] in bootstrap:
                    route.fulfill(
                        path=str(bootstrap[url.path.rsplit("/", 1)[-1]]),
                        headers={"Access-Control-Allow-Origin": "*"},
                    )
                else:
                    external.append(route.request.url)
                    route.abort()

            for width in (1440, 1024, 390, 320):
                context = browser.new_context(
                    viewport={"width": width, "height": 900}, color_scheme="light"
                )
                context.route("**/*", respond)
                page = context.new_page()
                page.on("pageerror", lambda error: errors.append(str(error)))
                for mode in ("light", "dark"):
                    for name in pages:
                        page.goto(f"https://appearance.test/{name}")
                        page.evaluate(
                            "mode => { localStorage.setItem('theme', mode); location.reload(); }",
                            mode,
                        )
                        page.wait_for_load_state("load")
                        page.locator("html[data-bs-theme='" + mode + "']").wait_for()
                        page.evaluate("document.fonts.ready")
                        preferences = page.locator(
                            '[aria-controls="workspacePreferences"]'
                        )
                        if preferences.is_visible():
                            preferences.click()
                            page.locator("#workspacePreferences.show").wait_for()
                        self.assertTrue(
                            page.locator("#color-mode-toggle").is_visible(),
                            (name, width),
                        )
                        geometry = page.evaluate(
                            """() => ({width: innerWidth, scrollWidth: document.documentElement.scrollWidth,
                          duplicateIds: [...document.querySelectorAll('[id]')].map(e=>e.id).filter((id,i,a)=>a.indexOf(id)!==i),
                          fontLoaded: document.fonts.check('16px bootstrap-icons'),
                          iconContent: getComputedStyle(document.querySelector('[data-color-mode-icon]'), '::before').content,
                          bodyColor: getComputedStyle(document.body).color})"""
                        )
                        self.assertLessEqual(
                            geometry["scrollWidth"],
                            width,
                            (name, mode, width, geometry),
                        )
                        self.assertFalse(geometry["duplicateIds"], (name, geometry))
                        self.assertTrue(geometry["fontLoaded"])
                        self.assertNotIn(
                            geometry["iconContent"], ("none", "normal", '""')
                        )
                        self.assertFalse(
                            page.evaluate(CONTRAST),
                            (name, mode, width, page.evaluate(CONTRAST)),
                        )
                        if name in {"public", "hindi"}:
                            self.assertTrue(page.locator(".sections").is_visible())
                            self.assertTrue(page.locator(".hero .trial").is_visible())
                            search = page.locator("#sample-search")
                            search.fill("lakshmi")
                            self.assertEqual(
                                page.locator(".register tbody tr:visible").count(), 1
                            )
                            search.fill("missing")
                            self.assertTrue(page.locator(".sample-result").is_visible())
                            search.clear()
                            for step in ("collect", "release", "record"):
                                page.locator(f'label[for="{step}"]').click()
                                self.assertTrue(
                                    page.locator(f".story .{step}").is_visible()
                                )
                            page.locator(".plans summary").last.click()
                            self.assertTrue(
                                page.locator(".plans details").last.evaluate(
                                    "e=>e.open"
                                )
                            )
                            page.locator(".plans summary").last.click()
                            page.evaluate("window.scrollTo(0, 0)")
                        elif name in {
                            "controls",
                            "invoice",
                            "management",
                            "signin",
                            "subscription",
                        }:
                            self.assertEqual(
                                page.locator(".navbar-toggler-icon").evaluate(
                                    "e=>getComputedStyle(e).filter"
                                ),
                                "none",
                            )
                        if name == "invoice":
                            self.assertEqual(
                                page.locator(".invoice-container").evaluate(
                                    "e=>getComputedStyle(e).color"
                                ),
                                "rgb(32, 43, 42)",
                            )
                        records.append({"page": name, "mode": mode, **geometry})
                        if width in (1440, 390):
                            page.screenshot(
                                path=str(OUT / f"{name}-{mode}-{width}.png"),
                                full_page=True,
                            )
                self.exercise(page, context)
                context.close()
            browser.close()
        self.assertFalse(errors, errors)
        # Hyperscript is an existing unused external script, deliberately blocked.
        self.assertTrue(all("hyperscript.org" in url for url in external), external)
        (OUT / "results.json").write_text(
            json.dumps(records, indent=2) + "\n", encoding="utf-8"
        )

    def exercise(self, page, context):
        page.goto("https://appearance.test/controls")
        search = page.locator("#review-search")
        search.fill("Keep this unsaved value")

        def choose(mode):
            page.locator("#color-mode-toggle").click()
            page.locator(f'[data-bs-theme-value="{mode}"]').click()
            self.assertEqual(
                page.locator(f'[data-bs-theme-value="{mode}"]').get_attribute(
                    "aria-pressed"
                ),
                "true",
            )
            self.assertEqual(
                page.locator("#color-mode-toggle").evaluate(
                    "e=>e===document.activeElement"
                ),
                True,
            )

        choose("light")
        page.emulate_media(color_scheme="dark")
        self.assertEqual(page.locator("html").get_attribute("data-bs-theme"), "light")
        choose("auto")
        self.assertEqual(page.locator("html").get_attribute("data-bs-theme"), "dark")
        page.emulate_media(color_scheme="light")
        page.locator("html[data-bs-theme='light']").wait_for()
        choose("dark")
        self.assertEqual(search.input_value(), "Keep this unsaved value")
        self.assertIsNone(page.locator("html").get_attribute("data-ui-density"))
        page.locator(".select2-selection").click()
        self.assertTrue(page.locator(".select2-dropdown").is_visible())
        page.keyboard.press("Escape")
        page.get_by_role("button", name="Review details", exact=True).click()
        page.get_by_role("dialog").wait_for(state="visible")
        page.get_by_role("button", name="Close", exact=True).click()
        page.get_by_role("dialog").wait_for(state="hidden")
        # Verify Bootstrap's dropdown keyboard navigation and Escape return focus.
        page.locator("#color-mode-toggle").focus()
        page.keyboard.press("ArrowDown")
        self.assertTrue(page.locator(".color-mode-menu").is_visible())
        page.keyboard.press("Escape")
        self.assertTrue(
            page.locator("#color-mode-toggle").evaluate("e=>e===document.activeElement")
        )
        other = context.new_page()
        other.goto("https://appearance.test/public")
        other.evaluate("localStorage.setItem('theme','light')")
        page.locator("html[data-bs-theme='light']").wait_for()
        other.close()
        choose("dark")
        page.emulate_media(media="print")
        self.assertFalse(page.locator("#color-mode-toggle").is_visible())
        self.assertEqual(
            page.locator("body").evaluate("e=>getComputedStyle(e).color"),
            "rgb(32, 43, 42)",
        )
        page.emulate_media(media="screen")
