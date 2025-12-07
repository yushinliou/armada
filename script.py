"""
Armada Exhibitors 爬蟲
爬取 https://armada.nu/student/exhibitors?id=1-90 的公司資訊

安裝需求：
pip install playwright
playwright install chromium

使用方式：
python armada_scraper_final.py
"""

from playwright.sync_api import sync_playwright
import csv
import time
from typing import Dict, Optional

def extract_company_info(page, company_id: int) -> Optional[Dict]:
    """
    從公司頁面提取資訊
    """
    try:
        url = f"https://armada.nu/student/exhibitors?id={company_id}"
        print(f"正在爬取 ID {company_id}: {url}")
        
        # 前往頁面
        response = page.goto(url, wait_until="domcontentloaded", timeout=30000)
        
        # 檢查是否成功載入
        if not response or response.status != 200:
            print(f"  ✗ 無法載入頁面 (status: {response.status if response else 'None'})")
            return None
        
        # 等待內容載入
        time.sleep(2)
        
        # 初始化資料
        data = {
            "Company": "NA",
            "Employment": "NA",
            "Industries": "NA",
            "Programs": "NA",
            "Link": "NA"
        }
        
        # 1. 取得公司名稱 (h1)
        try:
            company_name_element = page.query_selector("h1.font-bebas-neue")
            if company_name_element:
                data["Company"] = company_name_element.inner_text().strip()
                print(f"  ✓ 公司名稱: {data['Company']}")
            else:
                print(f"  ✗ 找不到公司名稱")
                return None  # 如果連公司名稱都找不到，這個頁面可能無效
        except Exception as e:
            print(f"  ✗ 取得公司名稱錯誤: {e}")
            return None
        
        # 2. 取得公司連結 (Link)
        try:
            link_element = page.query_selector("a[rel='noopener noreferrer'][target='_blank']")
            if link_element:
                href = link_element.get_attribute("href")
                if href:
                    data["Link"] = href.strip()
                    print(f"  ✓ 公司連結: {data['Link']}")
        except Exception as e:
            print(f"  ⚠ 取得公司連結錯誤: {e}")
        
        # 3. 找所有的 h2 標題並取得其下的內容
        try:
            # 取得所有 h2 元素
            h2_elements = page.query_selector_all("h2.font-bebas-neue")
            
            for h2 in h2_elements:
                h2_text = h2.inner_text().strip()
                print(f"  → 找到 h2: {h2_text}")
                
                # 根據 h2 的文字內容決定要填入哪個欄位
                field_name = None
                if "Employment" in h2_text:
                    field_name = "Employment"
                elif "Industries" in h2_text or "Industry" in h2_text:
                    field_name = "Industries"
                elif "Program" in h2_text:
                    field_name = "Programs"
                
                if field_name:
                    # 找 h2 下面的所有標籤元素
                    # 取得 h2 的父元素
                    parent = h2.evaluate_handle("el => el.parentElement")
                    
                    # 在父元素中找所有的 div 標籤（包含 inline-flex 的那些）
                    tag_elements = parent.query_selector_all("div.inline-flex")
                    
                    tags = []
                    for tag_elem in tag_elements:
                        tag_text = tag_elem.inner_text().strip()
                        if tag_text:
                            tags.append(tag_text)
                    
                    # 如果找不到 inline-flex，嘗試找其他可能的標籤容器
                    if not tags:
                        # 找所有包含 border 和 rounded 類的元素
                        alt_tags = parent.query_selector_all("div.rounded-full, span.rounded-full, div[class*='badge'], div[class*='tag']")
                        for tag_elem in alt_tags:
                            tag_text = tag_elem.inner_text().strip()
                            if tag_text and len(tag_text) < 100:  # 避免抓到太長的文字
                                tags.append(tag_text)
                    
                    if tags:
                        data[field_name] = ", ".join(tags)
                        print(f"    {field_name}: {data[field_name]}")
                    else:
                        print(f"    {field_name}: 無資料")
                    
        except Exception as e:
            print(f"  ⚠ 取得 h2 內容錯誤: {e}")
        
        return data
        
    except Exception as e:
        print(f"  ✗ 爬取 ID {company_id} 時發生錯誤: {e}")
        return None

def main():
    print("=" * 60)
    print("Armada Exhibitors 爬蟲")
    print("=" * 60)
    print()
    
    # 設定要爬取的 ID 範圍
    start_id = 1
    end_id = 90
    
    all_companies = []
    
    with sync_playwright() as p:
        print("正在啟動瀏覽器...")
        browser = p.chromium.launch(headless=True)  # 設為 False 可以看到瀏覽器
        
        # 建立一個新的 context，設定 viewport 和 user agent
        context = browser.new_context(
            viewport={'width': 1920, 'height': 1080},
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        )
        page = context.new_page()
        
        print(f"開始爬取 ID {start_id} 到 {end_id}...\n")
        
        # 遍歷每個 ID
        for company_id in range(start_id, end_id + 1):
            print(f"\n[{company_id}/{end_id}]", end=" ")
            
            company_data = extract_company_info(page, company_id)
            
            if company_data:
                all_companies.append(company_data)
                print(f"  ✓ 成功")
            else:
                print(f"  ✗ 跳過")
            
            # 避免請求過快
            time.sleep(0.5)
        
        # 關閉瀏覽器
        browser.close()
    
    # 儲存結果為 CSV
    if all_companies:
        output_file = "armada_companies.csv"
        
        with open(output_file, 'w', newline='', encoding='utf-8-sig') as csvfile:
            fieldnames = ["Company", "Employment", "Industries", "Programs", "Link"]
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            
            writer.writeheader()
            writer.writerows(all_companies)
        
        print("\n" + "=" * 60)
        print(f"✓ 完成! 共爬取 {len(all_companies)} 間公司")
        print(f"✓ 結果已儲存至: {output_file}")
        print("=" * 60)
        
        # 顯示前幾筆資料作為範例
        print("\n前 3 筆資料預覽:")
        print("-" * 60)
        for i, company in enumerate(all_companies[:3], 1):
            print(f"\n{i}. {company['Company']}")
            print(f"   Employment: {company['Employment']}")
            print(f"   Industries: {company['Industries']}")
            print(f"   Programs: {company['Programs']}")
            print(f"   Link: {company['Link']}")
    else:
        print("\n⚠ 警告: 沒有成功爬取任何公司資訊")

if __name__ == "__main__":
    main()