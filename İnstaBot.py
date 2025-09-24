from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import re, time

class InstagramBot:
    def __init__(self, username, password, headless=False):
        self.username = username
        self.password = password
        opts = webdriver.ChromeOptions()
        if headless:
            opts.add_argument("--headless=new")
        opts.add_argument("--start-maximized")
        self.driver = webdriver.Chrome(options=opts)
        self.wait = WebDriverWait(self.driver, 15)

    def giris(self):
        d, w = self.driver, self.wait
        d.get("https://www.instagram.com/accounts/login/")
        # Kullanıcı adı / şifre
        w.until(EC.presence_of_element_located((By.NAME, "username"))).send_keys(self.username)
        d.find_element(By.NAME, "password").send_keys(self.password)
        # Login butonu: name/aria-label bazlı veya type=submit
        d.find_element(By.CSS_SELECTOR, "button[type='submit']").click()

        # “Save Your Login Info?” ve “Notifications” dialogları gelirse kapat
        try:
            w.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(., 'Şimdi Değil') or contains(., 'Not Now')]"))).click()
        except TimeoutException:
            pass
        try:
            w.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(., 'Şimdi Değil') or contains(., 'Not Now')]"))).click()
        except TimeoutException:
            pass

    def _open_followers_dialog(self, profile_username=None):
        d, w = self.driver, self.wait
        profile = profile_username or self.username
        d.get(f"https://www.instagram.com/{profile}/")
        # Followers link: href içinde /followers/
        w.until(EC.element_to_be_clickable((By.XPATH, "//a[contains(@href, '/followers/')]"))).click()
        # Dialog ve içindeki scroll kapsayıcısı (UL) hazır mı?
        dialog = w.until(EC.presence_of_element_located((By.CSS_SELECTOR, "div[role='dialog']")))
        ul = w.until(EC.presence_of_element_located((By.CSS_SELECTOR, "div[role='dialog'] ul")))
        return dialog, ul

    def tum_takipcileri_al(self, max_count=None):
        _, ul = self._open_followers_dialog()
        d = self.driver

        seen = set()
        stable_runs = 0
        MAX_STABLE = 3  # artış olmayınca kaç deneme sonra bırakayım?

        while True:
            # Mevcut linkleri al
            anchors = ul.find_elements(By.CSS_SELECTOR, "a[href^='/'][href$='/']")
            for a in anchors:
                href = a.get_attribute("href")  # tam URL döner
                # Profil linklerini yakala: https://www.instagram.com/<kullanici>/
                m = re.match(r"https?://(www\.)?instagram\.com/([^/]+)/$", href or "")
                if m:
                    user = m.group(2)
                    # IG alt sayfalarını ele (accounts, explore vs) ele
                    if user not in ("accounts", "explore") and not user.startswith("p/"):
                        seen.add(user)

            old_len = len(seen)

            # Dialog içini scroll et (en sağlam yöntem)
            d.execute_script("arguments[0].scrollTop = arguments[0].scrollHeight;", ul)
            time.sleep(1.0)

            # Yeni kullanıcı geldi mi?
            anchors = ul.find_elements(By.CSS_SELECTOR, "a[href^='/'][href$='/']")
            for a in anchors:
                href = a.get_attribute("href")
                m = re.match(r"https?://(www\.)?instagram\.com/([^/]+)/$", href or "")
                if m:
                    user = m.group(2)
                    if user not in ("accounts", "explore") and not user.startswith("p/"):
                        seen.add(user)

            if max_count and len(seen) >= max_count:
                break

            if len(seen) == old_len:
                stable_runs += 1
            else:
                stable_runs = 0

            if stable_runs >= MAX_STABLE:
                break

        print(f"Toplam takipçi: {len(seen)}")
        return list(seen)

    def takip_et(self, target_user):
        d, w = self.driver, self.wait
        d.get(f"https://www.instagram.com/{target_user}/")
        # Buton metni ile karar ver (TR/EN destekli)
        try:
            btn = w.until(EC.presence_of_element_located(
                (By.XPATH, "//button[contains(., 'Takip Et') or contains(., 'Follow') or contains(., 'Takiptesin') or contains(., 'Following')]")
            ))
            text = btn.text.strip().lower()
            if any(t in text for t in ["takiptesin", "following"]):
                print("Zaten takiptesin.")
            else:
                btn.click()
        except TimeoutException:
            print("Takip butonu bulunamadı.")

    def takip_birak(self, target_user):
        d, w = self.driver, self.wait
        d.get(f"https://www.instagram.com/{target_user}/")
        try:
            btn = w.until(EC.presence_of_element_located(
                (By.XPATH, "//button[contains(., 'Takiptesin') or contains(., 'Following') or contains(., 'Takip Et') or contains(., 'Follow')]")
            ))
            text = btn.text.strip().lower()
            if any(t in text for t in ["takiptesin", "following"]):
                btn.click()
                # Açılan onay penceresinde “Takibi Bırak / Unfollow”
                try:
                    w.until(EC.element_to_be_clickable(
                        (By.XPATH, "//button[contains(., 'Takibi Bırak') or contains(., 'Unfollow')]")
                    )).click()
                except TimeoutException:
                    pass
            else:
                print("Zaten takipte değilsin.")
        except TimeoutException:
            print("Takip/Unfollow butonu bulunamadı.")

    def takipcileri_dosyaya_kaydet(self, path="takipciler.txt", max_count=None):
        users = self.tum_takipcileri_al(max_count=max_count)
        with open(path, "w", encoding="utf-8") as f:
            for u in users:
                f.write(u + "\n")
        print(f"Kaydedildi: {path}")

    def cikis(self):
        self.driver.quit()
