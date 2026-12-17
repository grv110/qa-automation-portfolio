"""Playwright acceptance tests for the local shop fixture."""
import os
import unittest
from playwright.sync_api import sync_playwright, expect


SHOP = """<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Notebook shop</title>
<style>
body{background:#e9f4f6;color:#193853;font:18px system-ui;margin:8vh auto;width:min(92%,430px)}
main{background:white;border-radius:18px;padding:24px}input,button{padding:12px;font:inherit;width:100%;box-sizing:border-box;margin:8px 0 20px;border-radius:8px;border:1px solid #628395}button{background:#005855;color:white;cursor:pointer}button:disabled{opacity:.55} [role=alert]{color:#95350d}
</style>
<main>
<h1>Field notebook</h1>
<p>₹250 each · Free shipping from ₹1,000</p>
<form novalidate>
<label>Quantity (1–10)<input name="qty" type="number" value="1"></label>
<label>Receipt email<input name="email" type="email" required></label>
<p role="alert"></p>
<p id="total"></p>
<button>Place order</button>
<p role="status"></p>
</form>
</main>
<script>
const form=document.querySelector('form'), qty=form.elements.qty, email=form.elements.email;
const alertBox=form.querySelector('[role=alert]'), total=document.querySelector('#total');
function update(){
  const n=qty.valueAsNumber;
  const valid=Number.isInteger(n)&&n>=1&&n<=10;
  alertBox.textContent=valid?'':'Enter a whole number from 1 to 10.';
  total.textContent=valid?'Total ₹'+(250*n+(n<4?50:0)):'';
  return valid;
}
form.oninput=update;
form.onsubmit=e=>{
  e.preventDefault();
  if(!update())return;
  if(!email.validity.valid){alertBox.textContent='Enter a valid email.';return}
  form.querySelector('[role=status]').textContent='Order confirmed. '+total.textContent;
  for(const control of form.elements)control.disabled=true;
};
update();
</script>
</html>
"""


class CheckoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        runtime = sync_playwright().start()
        cls.addClassCleanup(runtime.stop)
        engine = os.getenv("BROWSER", "chromium")
        if engine not in ("chromium", "firefox", "webkit"):
            raise ValueError("Use chromium, firefox or webkit")
        path = os.getenv("CHROMIUM_PATH") if engine == "chromium" else None
        cls.browser = getattr(runtime, engine).launch(executable_path=path)
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        self.page = self.browser.new_page()
        self.addCleanup(self.page.close)
        self.page.set_content(SHOP)
        self.qty = self.page.get_by_role("spinbutton")
        self.email = self.page.get_by_label("Receipt email")
        self.submit = self.page.get_by_role("button", name="Place order")
        self.error = self.page.get_by_role("alert")
        self.status = self.page.get_by_role("status")

    def test_shipping_boundaries(self):
        for qty, amount in [(1, 300), (3, 800), (4, 1000), (10, 2500)]:
            with self.subTest(qty=qty):
                self.qty.fill(str(qty))
                expect(self.page.locator("#total")).to_have_text(f"Total ₹{amount}")

    def test_invalid_quantities_block_orders(self):
        self.email.fill("qa@example.test")
        for value in ["", "-1", "0", "1.5", "11"]:
            with self.subTest(value=value):
                self.qty.fill(value)
                self.submit.click()
                expect(self.error).to_contain_text("whole number")
                expect(self.status).to_be_empty()
                expect(self.page.locator("#total")).to_be_empty()

    def test_email_validation_and_recovery(self):
        for value in ["", "broken"]:
            self.email.fill(value)
            self.submit.click()
            expect(self.error).to_have_text("Enter a valid email.")
            expect(self.status).to_be_empty()
        self.email.fill("qa@example.test")
        self.submit.click()
        expect(self.error).to_be_empty()
        expect(self.status).to_have_text("Order confirmed. Total ₹300")

    def test_prevent_repeat_submission(self):
        self.email.fill("qa@example.test")
        self.qty.fill("4")
        self.submit.click()
        expect(self.status).to_have_text("Order confirmed. Total ₹1000")
        expect(self.submit).to_be_disabled()
        expect(self.qty).to_be_disabled()

    def test_mobile_checkout(self):
        self.page.set_viewport_size({"width": 360, "height": 740})
        self.assertTrue(self.page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        self.email.fill("mobile@example.test")
        self.submit.click()
        expect(self.status).to_contain_text("Order confirmed")
