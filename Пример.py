import re
from playwright.sync_api import Playwright, sync_playwright, expect


def run(playwright: Playwright) -> None:
    browser = playwright.chromium.launch(headless=False)
    context = browser.new_context()
    page = context.new_page()

    # 1. Открываем сайт
    page.goto("https://www.litres.ru/", wait_until="domcontentloaded", timeout=60000)
    page.wait_for_selector("input[placeholder='Искать на Литрес']")

    # 2. Поиск книги
    page.locator("input[placeholder='Искать на Литрес']").fill("преступление и наказание")
    page.locator("button[data-testid='search__button']").click()

    # Проверка: хотя бы одна обложка книги появилась
    page.wait_for_selector("[data-testid='adaptiveCover__img']")
    expect(page.locator("[data-testid='adaptiveCover__img']").first).to_be_visible()

    # 3. Открываем первую книгу
    with page.expect_popup() as page1_info:
        page.locator("[data-testid='adaptiveCover__img']").first.click()
    page1 = page1_info.value

    # Проверка: заголовок книги
    page1.wait_for_selector("h1")
    expect(page1.get_by_role("heading", name=re.compile("Преступление и наказание"))).to_be_visible()

    # 4. Закрываем баннер cookies, если появился
    try:
        cookie_accept = page1.get_by_role("button", name="Принять")
        cookie_accept.wait_for(timeout=5000)
        cookie_accept.click()
        print("Баннер cookies закрыт")
    except:
        print("Баннер cookies не появился")

    # 5. Добавляем книгу в корзину
    add_to_cart_btn = page1.locator("button[data-testid='book__addToCartButton']")
    add_to_cart_btn.wait_for(state="visible", timeout=10000)
    add_to_cart_btn.scroll_into_view_if_needed()
    add_to_cart_btn.click()

    # Проверка: кнопка сменилась на "Перейти"
    page1.wait_for_selector("button:has-text('Перейти')", timeout=10000)
    expect(page1.locator("button:has-text('Перейти')")).to_be_visible()

    # 6. Программное отключение модалки акции
    page1.evaluate("""
        (() => {
            const modal = document.querySelector('#litres-modal-container');
            if (modal) {
                modal.style.pointerEvents = 'none';
                modal.style.display = 'none';
                modal.setAttribute('aria-hidden', 'true');
            }
        })();
    """)
    page1.mouse.wheel(0, 1)
    page1.wait_for_timeout(100)
    print("Модалка отключена программно")

    # 7. Переход в корзину через кнопку "Перейти"
    page1.locator("button:has-text('Перейти')").click()

    # Проверка: корзина открылась
    page1.wait_for_selector("h1:has-text('Корзина')")
    expect(page1.get_by_role("heading", name="Корзина", exact=True)).to_be_visible()

    # Проверка: книга есть в корзине
    page1.wait_for_selector("[data-testid='cart__bookCardTitle--wrapper']", timeout=15000)
    expect(page1.locator("[data-testid='cart__bookCardTitle--wrapper']")).to_contain_text("Преступление и наказание")

    # 8. Переход к покупке
    purchase_btn = page1.locator("button:has-text('Перейти к покупке')")
    purchase_btn.wait_for(state="visible", timeout=10000)
    purchase_btn.click()
    print("Кнопка 'Перейти к покупке' нажата")

    # Проверка: появилось окно авторизации
    try:
        auth_popup = page1.locator("[data-testid='authorization-popup']")
        auth_popup.wait_for(state="visible", timeout=10000)

        close_btn = auth_popup.locator("[data-testid='authorization-popup__close-button']")
        close_btn.wait_for(state="visible", timeout=5000)
        close_btn.click()
        print("Окно авторизации закрыто")
    except:
        print("Окно авторизации не появилось — продолжаем")

    context.close()
    browser.close()


with sync_playwright() as playwright:
    run(playwright)

print("Тест прошел")
