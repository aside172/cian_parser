from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from bs4 import BeautifulSoup
import pandas as pd
import time
import re
import random
import os

class CianDownloadAndParse:
    def __init__(self):
        self.driver = None
        self.setup_driver()
        self.downloaded_pages = []
        
    def setup_driver(self):
        chrome_options = Options()
        chrome_options.add_argument('--disable-blink-features=AutomationControlled')
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
        
        CHROME = "chromedriver-mac-arm64/chromedriver"
        self.driver = webdriver.Chrome(service=Service(CHROME), options=chrome_options)
        self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        
        self.wait = WebDriverWait(self.driver, 20)
    
    def get_page_urls(self, pages=3):
        urls = []
        for page in range(1, pages + 1):
            url = f"https://www.cian.ru/cat.php?deal_type=sale&engine_version=2&offer_type=flat&p={page}&region=1"
            urls.append(url)
        return urls
    
    def wait_for_cards(self):
        selectors = [
            'article[data-name="CardComponent"]',
            '[data-testid="offer-card"]',
            '[class*="x31de4314"]',
            'article'
        ]
        
        for selector in selectors:
            try:
                cards = self.wait.until(
                    EC.presence_of_all_elements_located((By.CSS_SELECTOR, selector))
                )
                if cards:
                    return cards
            except:
                continue
        
        return []
    
    def extract_listing_links(self, url):
        try:
            self.driver.get(url)
            time.sleep(5)
            
            for i in range(1, 4):
                self.driver.execute_script(f"window.scrollTo(0, document.body.scrollHeight/{4-i});")
                time.sleep(1)
            
            cards = self.wait_for_cards()
            
            if not cards:
                return []
            
            offer_links = []
            for card in enumerate(cards):
                try:
                    link = self.get_card_link(card)
                    if link and 'cian.ru' in link and '/flat/' in link:
                        offer_links.append(link)
                except Exception as e:
                    continue
            
            return offer_links
            
        except Exception as e:
            return []
    
    def get_card_link(self, card):
        try:
            link_elem = card.find_element(By.CSS_SELECTOR, 'a')
            href = link_elem.get_attribute('href')
            return href
        except:
            card_html = card.get_attribute('outerHTML')
            link_match = re.search(r'href="(https?://[^"]*cian[^"]*flat/\d+[^"]*)"', card_html)
            return link_match.group(1) if link_match else ""
    
    def download_offer_pages(self, offer_links, download_folder='cian_pages'):
        if not os.path.exists(download_folder):
            os.makedirs(download_folder)
        
        downloaded_files = []
        
        for i, link in enumerate(offer_links, 1):
            try:
                self.driver.get(link)
                time.sleep(2)
                
                try:
                    self.wait.until(EC.presence_of_element_located((By.TAG_NAME, 'body')))
                except:
                    pass
                
                page_html = self.driver.page_source
                
                offer_id_match = re.search(r'/flat/(\d+)/', link)
                offer_id = offer_id_match.group(1) if offer_id_match else f"offer_{i}"
                
                filename = f"{download_folder}/{offer_id}.html"
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(page_html)
                
                downloaded_files.append(filename)
                
                if i < len(offer_links):
                    delay = random.uniform(0, 1)
                    time.sleep(delay)
                    
            except Exception as e:
                continue
        
        return downloaded_files
    
    def collect_all_links(self, pages=3):
        all_links = []
        page_urls = self.get_page_urls(pages)
        
        for url in enumerate(page_urls, 1):
            links = self.extract_listing_links(url)
            all_links.extend(links)
            
            if i < pages:
                time.sleep(random.uniform(3, 5))
        
        return all_links
    
    def download_all_pages(self, pages=3, max_offers=20):
        all_links = self.collect_all_links(pages)
        
        if len(all_links) > max_offers:
            all_links = all_links[:max_offers]
        
        downloaded_files = self.download_offer_pages(all_links)
        
        return downloaded_files
    
    def parse_html_file(self, html_file):
        try:
            with open(html_file, 'r', encoding='utf-8') as f:
                html_content = f.read()
            
            soup = BeautifulSoup(html_content, 'html.parser')
            
            offer_data = {
                'offer_id': self.extract_offer_id_from_html(soup, html_file),
                'title': self.extract_title_from_html(soup),
                'address': self.extract_address_from_html(soup),
                'district': self.extract_district_from_html(soup),
                'price': self.extract_price_from_html(soup),
                'total_area': self.extract_total_area_from_html(soup),
                'rooms': self.extract_rooms_from_html(soup),
                'floor': self.extract_floor_from_html(soup),
                'floors_total': self.extract_floors_total_from_html(soup),
                'house_type': self.extract_house_type_from_html(soup),
                'year_built': self.extract_year_built_from_html(soup),
                'description': self.extract_description_from_html(soup),
                'link': self.extract_link_from_html(soup, html_file)
            }
            
            return offer_data
            
        except Exception as e:
            return None
    
    def extract_offer_id_from_html(self, soup, html_file):
        try:
            filename = os.path.basename(html_file)
            id_match = re.search(r'(\d+)\.html', filename)
            if id_match:
                return id_match.group(1)
            
            scripts = soup.find_all('script')
            scripts_text = ' '.join([script.string for script in scripts if script.string])
            id_match = re.search(r'/flat/(\d+)/', scripts_text)
            if id_match:
                return id_match.group(1)
                
        except:
            pass
        
        return "unknown"
    
    def extract_title_from_html(self, soup):
        try:
            title_elem = soup.find('h1')
            if title_elem:
                return title_elem.get_text(strip=True)
            
            meta_title = soup.find('meta', property='og:title')
            if meta_title and meta_title.get('content'):
                return meta_title['content']
                
        except:
            pass
        
        return ""
    
    def extract_price_from_html(self, soup):
        try:
            scripts = soup.find_all('script')
            scripts_text = ' '.join([script.string for script in scripts if script.string])
            
            price_match = re.search(r'"price"\s*:\s*(\d+)', scripts_text)
            if price_match:
                return int(price_match.group(1))
            
            text = soup.get_text()
            price_match = re.search(r'(\d[\d\s]*)\s*[₽Руб]', text)
            if price_match:
                return int(re.sub(r'[^\d]', '', price_match.group(1)))
                
        except:
            pass
        
        return 0
    
    def extract_address_from_html(self, soup):
        try:
            meta_desc = soup.find('meta', property='og:description')
            if meta_desc and meta_desc.get('content'):
                desc = meta_desc['content']
                if 'Москва' in desc:
                    return desc
            
            scripts = soup.find_all('script')
            scripts_text = ' '.join([script.string for script in scripts if script.string])
            address_match = re.search(r'"address"\s*:\s*"([^"]+)"', scripts_text)
            if address_match:
                return address_match.group(1)
                
        except:
            pass
        
        return "Москва"
    
    def extract_district_from_html(self, soup):
        try:
            address = self.extract_address_from_html(soup)
            if not address:
                return ""
            
            moscow_districts = ['ЦАО', 'САО', 'СВАО', 'ВАО', 'ЮВАО', 'ЮАО', 'ЮЗАО', 'ЗАО', 'СЗАО', 'ЗелАО', 'ТАО']
            
            for district in moscow_districts:
                if district in address:
                    return district
                    
        except:
            pass
        
        return ""
    
    def extract_total_area_from_html(self, soup):
        try:
            text = soup.get_text()
            area_match = re.search(r'(\d+[,.]?\d*)\s*м²', text)
            if area_match:
                return float(area_match.group(1).replace(',', '.'))
                
        except:
            pass
        
        return 0
    
    def extract_rooms_from_html(self, soup):
        try:
            text = soup.get_text()
            rooms_match = re.search(r'(\d+)\s*[-]?комн', text)
            if rooms_match:
                return int(rooms_match.group(1))
            
            if 'студия' in text.lower():
                return 0
                
        except:
            pass
        
        return 0
    
    def extract_floor_from_html(self, soup):
        try:
            blocks = soup.find_all("div", {"data-name": "ObjectFactoidsItem"})
            for block in blocks:
                text = block.get_text(" ", strip=True)
                if "Этаж" in text:
                    m = re.search(r"(\d+)\s*из\s*(\d+)", text)
                    if m:
                        return int(m.group(1))
        except:
            pass
        return ""
    
    def extract_floors_total_from_html(self, soup):
        try:
            blocks = soup.find_all("div", {"data-name": "ObjectFactoidsItem"})
            for block in blocks:
                text = block.get_text(" ", strip=True)
                if "Этаж" in text:
                    m = re.search(r"(\d+)\s*из\s*(\d+)", text)
                    if m:
                        return int(m.group(2))
        except:
            pass
        return ""

    
    def extract_house_type_from_html(self, soup):
        try:
            items = soup.find_all("div", {"data-name": "ObjectFactoidsItem"})
            for item in items:
                spans = item.find_all("span")
                if len(spans) < 2:
                    continue

                label = spans[0].get_text(strip=True)
                value = spans[-1].get_text(strip=True)

                if "Тип дома" in label:
                    return value
        except:
            pass
        
        try:
            blocks = soup.find_all("div", {"data-name": "OfferSummaryInfoItem"})
            for block in blocks:
                ps = block.find_all("p")
                if len(ps) < 2:
                    continue

                label = ps[0].get_text(strip=True)
                value = ps[1].get_text(strip=True)

                if "Тип дома" == label or "Тип дома" in label:
                    return value
        except:
            pass
        
        return ""

    
    def extract_year_built_from_html(self, soup):
        try:
            blocks = soup.find_all("div", {"data-name": "ObjectFactoidsItem"})
            for block in blocks:
                text = block.get_text(" ", strip=True)
                if "Год постройки" in text:
                    m = re.search(r"(\d{4})", text)
                    if m:
                        year = int(m.group(1))
                        if 1900 <= year <= 2035:
                            return year
        except:
            pass
        return ""

    def clean_text(self, text: str) -> str:
        if not text:
            return ""
        text = re.sub(r'\s+', ' ', text)
        text = text.strip()
        return text
    

    def extract_description_from_html(self, soup):
        try:
            desc_block = soup.find("div", {"id": "description"})
            if desc_block:
                raw = desc_block.get_text(" ", strip=True)
                return self.clean_text(raw)
        except:
            pass

        try:
            jsonld = soup.find("script", {"type": "application/ld+json"})
            if jsonld and jsonld.string:
                raw = jsonld.string
                m = re.search(r'"description"\s*:\s*"([^"]+)"', raw)
                if m:
                    return self.clean_text(m.group(1))
        except:
            pass

        return ""

    
    def extract_link_from_html(self, soup, html_file):
        try:
            jsonld = soup.find("script", {"type": "application/ld+json"})
            if jsonld:
                txt = jsonld.string
                if txt and '"url"' in txt:
                    m = re.search(r'"url"\s*:\s*"([^"]+)"', txt)
                    if m:
                        return m.group(1)
        except:
            pass

        try:
            meta = soup.find("meta", {"property": "og:url"})
            if meta and meta.get("content"):
                return meta["content"]
        except:
            pass

        try:
            offer_id = self.extract_offer_id_from_html(soup, html_file)
            return f"https://www.cian.ru/sale/flat/{offer_id}/"
        except:
            return ""

    
    def parse_downloaded_pages(self, downloaded_files):
        all_offers = []
        
        for html_file in enumerate(downloaded_files, 1):
            offer_data = self.parse_html_file(html_file)
            if offer_data:
                all_offers.append(offer_data)
        
        return all_offers
    
    def save_to_csv(self, data, filename='cian_complete.csv'):
        if data:
            df = pd.DataFrame(data)
            df.to_csv(filename, index=False, encoding='utf-8-sig')
            return True
        else:
            return False
    
    def close(self):
        if self.driver:
            self.driver.quit()

def main():
    parser = CianDownloadAndParse()
    
    try:
        downloaded_files = parser.download_all_pages(pages=3, max_offers=100)
        
        if not downloaded_files:
            return
        
        offers = parser.parse_downloaded_pages(downloaded_files)
        
        parser.save_to_csv(offers, 'cian_raw.csv')
        
    except Exception as e:
        print(f"Error: {e}")
    finally:
        parser.close()

if __name__ == "__main__":
    main()