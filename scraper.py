import argparse
import time
import re
import pandas as pd
from playwright.sync_api import sync_playwright

def scrape_gmaps(search_query, total_results=10):
    results = []
    
    with sync_playwright() as p:
        # Launch browser. headless=False is recommended to avoid detection, but can be True if preferred
        browser = p.chromium.launch(headless=False)
        context = browser.new_context(locale="id-ID") # Set locale to Indonesian
        page = context.new_page()
        
        print(f"Membuka Google Maps untuk pencarian: '{search_query}'...")
        page.goto("https://www.google.com/maps", timeout=60000)
        page.wait_for_timeout(3000)
        
        # Handle cookie consent if any
        try:
            accept_btn = page.locator('button:has-text("Accept all"), button:has-text("Setuju"), button:has-text("Terima semua"), button[aria-label*="Accept all"]').first
            if accept_btn.count() > 0:
                accept_btn.click()
                page.wait_for_timeout(2000)
        except Exception:
            pass
        
        # Fill search box and press Enter
        try:
            search_box = page.locator('input#searchboxinput, input[name="q"], input[aria-label="Search Google Maps"], input[aria-label="Telusuri Google Maps"]').first
            search_box.wait_for(state="visible", timeout=15000)
            search_box.fill(search_query)
            page.keyboard.press("Enter")
            page.wait_for_timeout(5000)
        except Exception as e:
            print("Gagal menemukan kotak pencarian. Menyimpan screenshot untuk debug...")
            page.screenshot(path="error_searchbox.png")
            browser.close()
            return []
        
        # Wait for the results feed
        try:
            page.wait_for_selector('div[role="feed"]', timeout=15000)
        except Exception:
            print("Tidak menemukan panel hasil pencarian. Mungkin tidak ada hasil.")
            browser.close()
            return []
            
        print("Mencari daftar tempat (scrolling)...")
        
        # Scroll the feed to load more results if needed
        previously_counted = 0
        while len(results) < total_results:
            elements = page.locator('div[role="feed"] > div > div > a').element_handles()
            
            if len(elements) == previously_counted:
                # Try scrolling to the bottom of the feed
                page.evaluate('document.querySelector(\'div[role="feed"]\').scrollBy(0, 5000)')
                page.wait_for_timeout(3000)
                elements = page.locator('div[role="feed"] > div > div > a').element_handles()
                
                # If still no new elements, we've reached the end
                if len(elements) == previously_counted:
                    print("Telah mencapai akhir hasil pencarian.")
                    break
            
            previously_counted = len(elements)
            print(f"Menemukan {previously_counted} tempat...")
            
            if previously_counted >= total_results:
                break
                
        # Get the target elements to process
        elements = page.locator('div[role="feed"] > div > div > a').element_handles()
        items_to_process = elements[:total_results]
        
        print(f"\nMemulai ekstraksi {len(items_to_process)} data...")
        
        for idx, item in enumerate(items_to_process):
            try:
                # Click the item to open details pane
                item.click()
                page.wait_for_timeout(3000) # Wait for details to load
                
                gmaps_link = page.url
                
                latitude = ""
                longitude = ""
                # Try to extract from URL
                match = re.search(r'@(-?\d+\.\d+),(-?\d+\.\d+)', gmaps_link)
                if match:
                    latitude = float(match.group(1))
                    longitude = float(match.group(2))
                
                # Title usually in h1.DUwDvf
                title = ""
                try:
                    title_locator = page.locator('h1.DUwDvf').first
                    if title_locator.count() > 0:
                        title = title_locator.inner_text().strip()
                except Exception:
                    pass
                
                # Category
                category = ""
                try:
                    cat_locator = page.locator('button[jsaction="pane.rating.category"]').first
                    if cat_locator.count() > 0:
                        category = cat_locator.inner_text().strip()
                    else:
                        cat_locator2 = page.locator('button.DkEaL').first
                        if cat_locator2.count() > 0:
                            category = cat_locator2.inner_text().strip()
                except Exception:
                    pass
                    
                # Rating and Total Reviews
                rating = ""
                reviews_count = ""
                rating_val = ""
                reviews_val = ""
                try:
                    rating_block = page.locator('div.F7nice').first
                    if rating_block.count() > 0:
                        txt = rating_block.inner_text().split('\n')
                        if len(txt) > 0:
                            rating = txt[0]
                            try: rating_val = float(rating.replace(',', '.'))
                            except: rating_val = rating
                        if len(txt) > 1:
                            reviews_count = txt[1].replace('(', '').replace(')', '')
                            try: reviews_val = float(reviews_count.replace(',', '').replace('.', '').replace('rb', '000').strip())
                            except: reviews_val = reviews_count
                except Exception:
                    pass
                
                # Address
                address = ""
                postal_code = ""
                state = ""
                city = ""
                try:
                    address_locator = page.locator('button[data-item-id="address"]').first
                    if address_locator.count() > 0:
                        address = address_locator.inner_text().replace("Alamat: ", "").strip()
                        post_match = re.search(r'\b\d{5}\b', address)
                        if post_match:
                            postal_code = post_match.group(0)
                        
                        parts = [p.strip() for p in address.split(',')]
                        if len(parts) >= 3:
                            for p in parts:
                                if "Kabupaten" in p or "Kota" in p:
                                    city = p
                                if "Jawa" in p or "Banten" in p or "Jakarta" in p or "Bali" in p or "Sumatera" in p or "Kalimantan" in p or "Sulawesi" in p:
                                    state = re.sub(r'\d+', '', p).strip()
                except Exception:
                    pass
                
                # Phone
                phone = ""
                try:
                    phone_locator = page.locator('button[data-tooltip*="Salin nomor telepon"], button[data-tooltip*="Copy phone number"]').first
                    if phone_locator.count() > 0:
                        phone = phone_locator.inner_text().strip()
                except Exception:
                    pass

                # Website
                website = ""
                try:
                    web_locator = page.locator('a[data-item-id="authority"], button[data-tooltip*="Buka situs web"], button[data-tooltip*="Open website"]').first
                    if web_locator.count() > 0:
                        website = web_locator.inner_text().strip()
                except Exception:
                    pass

                # Get entire text of the Overview tab for robust parsing
                overview_text = ""
                try:
                    overview_text = page.locator('div[role="main"]').last.inner_text()
                except Exception:
                    pass

                # Check-in / Check-out
                checkin_out = ""
                if overview_text:
                    lines = overview_text.split('\n')
                    ci_lines = [l.strip() for l in lines if "check" in l.lower() and ("in" in l.lower() or "out" in l.lower())]
                    checkin_out = " | ".join(ci_lines)

                # --- DEEP SCRAPING: PHOTOS ---
                photo_urls = ""
                photos = []
                try:
                    # 1. Search in background images (Cover photos are usually here)
                    bg_elements = page.locator('[style*="background-image"]').element_handles()
                    for bg in bg_elements:
                        style = bg.get_attribute("style")
                        if style and ("googleusercontent.com" in style or "ggpht.com" in style):
                            match = re.search(r'url\([&quot;"\']?(.*?)[&quot;"\']?\)', style)
                            if match:
                                src = match.group(1)
                                if "=" in src:
                                    src = src.split('=')[0] + "=s1600-k-no"
                                if src not in photos:
                                    photos.append(src)
                                    if len(photos) >= 5:
                                        break
                                        
                    # 2. Search in img tags
                    if len(photos) < 5:
                        img_elements = page.locator('img').element_handles()
                        for img in img_elements:
                            src = img.get_attribute("src")
                            if src and ("googleusercontent.com" in src or "ggpht.com" in src):
                                if "=" in src:
                                    src = src.split('=')[0] + "=s1600-k-no"
                                if src not in photos:
                                    photos.append(src)
                                    if len(photos) >= 5:
                                        break
                    
                    # 3. Fallback to streetview if no HD photos found
                    if len(photos) == 0:
                        img_elements = page.locator('img').element_handles()
                        for img in img_elements:
                            src = img.get_attribute("src")
                            if src and "streetviewpixels" in src:
                                # Try to increase resolution of streetview if possible
                                src = re.sub(r'w=\d+', 'w=1200', src)
                                src = re.sub(r'h=\d+', 'h=800', src)
                                if src not in photos:
                                    photos.append(src)
                                    if len(photos) >= 1:
                                        break
                                        
                    photo_urls = " | ".join(photos)
                except Exception:
                    pass

                # Find tab elements dynamically
                about_tab = None
                prices_tab = None
                try:
                    tabs = page.locator('button[role="tab"]').element_handles()
                    for tab in tabs:
                        txt = tab.inner_text().strip().lower()
                        if txt in ["tentang", "about"]:
                            about_tab = tab
                        elif txt in ["harga", "prices"]:
                            prices_tab = tab
                except Exception:
                    pass

                # --- DEEP SCRAPING: ABOUT TAB ---
                description = ""
                amenities = ""
                try:
                    if about_tab:
                        about_tab.click()
                        page.wait_for_timeout(3000) # Wait for panel to load
                        
                        about_text = page.locator('div[role="main"]').last.inner_text()
                        lines = [l.strip() for l in about_text.split('\n') if l.strip()]
                        
                        desc_lines = []
                        amenity_lines = []
                        # Exclude common UI words
                        exclude_words = ["tentang", "about", "ringkasan", "overview", "ulasan", "reviews", "harga", "prices", "google", "sarankan edit", "suggest an edit", "periksa ketersediaan", "check availability"]
                        
                        for line in lines:
                            line_lower = line.lower()
                            # Skip if matches excluded words, contains Rp (price), or contains dates/dots like "11-12 Jun" or "Hotel ·"
                            if any(ex in line_lower for ex in exclude_words) or "rp " in line_lower or "rp." in line_lower or "·" in line or "–" in line or (title and title.lower() == line_lower):
                                continue
                            if len(line) > 60: # Long sentences are description
                                desc_lines.append(line)
                            elif 3 < len(line) <= 40: # Short phrases are amenities
                                amenity_lines.append(line)
                                
                        description = "\n".join(desc_lines)
                        # Remove duplicates from amenities while preserving order
                        amenities = ", ".join(list(dict.fromkeys(amenity_lines)))
                except Exception:
                    pass

                # --- DEEP SCRAPING: PRICES TAB ---
                prices_info = ""
                try:
                    if prices_tab:
                        prices_tab.click()
                        page.wait_for_timeout(3000) # Wait for panel to load
                        
                        prices_text = page.locator('div[role="main"]').last.inner_text()
                        lines = [l.strip() for l in prices_text.split('\n') if l.strip()]
                        
                        valid_prices = []
                        for i, line in enumerate(lines):
                            if "Rp" in line:
                                vendor = lines[i-1] if i > 0 else "Vendor"
                                # Basic validation: vendor name shouldn't have Rp and shouldn't be too long
                                if "Rp" not in vendor and len(vendor) < 30 and "cancellation" not in vendor.lower() and "kamar" not in vendor.lower():
                                    valid_prices.append(f"{vendor}: {line}")
                        
                        prices_info = " | ".join(list(dict.fromkeys(valid_prices)))
                except Exception as e:
                    print(f"Error scraping prices: {e}")
                    pass

                if title:
                    print(f"[{idx+1}/{len(items_to_process)}] Berhasil ekstrak: {title}")
                    
                    results.append({
                        'query': search_query,
                        'name': title,
                        'name_for_emails': title,
                        'subtypes': category,
                        'category': category,
                        'type': category,
                        'phone': phone,
                        'website': website,
                        'address': address,
                        'street': '', 
                        'city': city,
                        'county': '',
                        'state': state,
                        'state_code': '',
                        'postal_code': postal_code,
                        'country': 'Indonesia',
                        'country_code': 'ID',
                        'latitude': latitude,
                        'longitude': longitude,
                        'h3': '',
                        'time_zone': 'Asia/Jakarta',
                        'plus_code': '',
                        'area_service': False,
                        'rating': rating_val,
                        'reviews': reviews_val,
                        'reviews_link': '',
                        'reviews_tags': '',
                        'reviews_per_score': '',
                        'reviews_per_score_1': '',
                        'reviews_per_score_2': '',
                        'reviews_per_score_3': '',
                        'reviews_per_score_4': '',
                        'reviews_per_score_5': '',
                        'photos_count': len(photos) if photos else '',
                        'photo': photos[0] if photos else '',
                        'street_view': '',
                        'logo': '',
                        'located_in': '',
                        'located_google_id': '',
                        'business_status': 'OPERATIONAL',
                        'working_hours': '', 
                        'working_hours_csv_compatible': '',
                        'other_hours': '',
                        'popular_times': '',
                        'typical_time_spent': '',
                        'range': '',
                        'prices': prices_info,
                        'reservation_links': '',
                        'booking_appointment_link': '',
                        'menu_link': '',
                        'order_links': '',
                        'about': amenities, 
                        'description': description, 
                        'posts': '',
                        'verified': False,
                        'owner_id': '',
                        'owner_title': title,
                        'owner_link': '',
                        'location_link': gmaps_link,
                        'location_reviews_link': '',
                        'place_id': '',
                        'google_id': '',
                        'cid': '',
                        'kgmid': '',
                        'reviews_id': '',
                        '_raw_rating': rating,
                        '_raw_reviews': reviews_count,
                        '_raw_checkin': checkin_out,
                        '_raw_photos': photo_urls
                    })
                
            except Exception as e:
                print(f"[{idx+1}/{len(items_to_process)}] Gagal mengekstrak data: {e}")
                
        browser.close()
        
    return results

def run_scraper(query, number, output_file):
    scraped_data = scrape_gmaps(query, total_results=number)
    
    if scraped_data:
        df = pd.DataFrame(scraped_data)
        
        for col in df.columns:
            if not str(col).startswith('_raw_'):
                df[col] = df[col].astype(str).str.replace('\n', ', ', regex=False).str.replace('None', '', regex=False)
                df[col] = df[col].str.replace('\ue0b0, ', '', regex=False).str.replace('\ue0c8, ', '', regex=False).str.replace('\ue0b0', '', regex=False).str.replace('\ue0c8', '', regex=False)
                df[col] = df[col].str.strip()
            
        df_excel = df.drop(columns=[col for col in df.columns if str(col).startswith('_raw_')])
        df_excel.to_excel(output_file, index=False)
        
        # Save to Word DOCX
        try:
            from docx import Document
            from docx.shared import Inches
            import io
            import requests
            doc = Document()
            doc.add_heading(f"Data Scraping: {query}", 0)
            
            for item in scraped_data:
                doc.add_heading(item.get("name", "Tanpa Nama"), level=1)
                
                # Basic Info
                p = doc.add_paragraph()
                p.add_run("Rating: ").bold = True
                p.add_run(f"{item.get('_raw_rating', '-')} ({item.get('_raw_reviews', '0')} review)\n")
                
                p.add_run("Kategori: ").bold = True
                p.add_run(f"{item.get('category', '-')}\n")
                
                p.add_run("Alamat: ").bold = True
                p.add_run(f"{item.get('address', '-')}\n")
                
                p.add_run("Telepon: ").bold = True
                p.add_run(f"{item.get('phone', '-')}\n")
                
                p.add_run("Website: ").bold = True
                p.add_run(f"{item.get('website', '-')}\n")
                
                p.add_run("Waktu Check-in/out: ").bold = True
                p.add_run(f"{item.get('_raw_checkin', '-')}\n")
                
                p.add_run("Link Google Maps: ").bold = True
                p.add_run(f"{item.get('location_link', '-')}")
                
                # Description
                doc.add_heading("Deskripsi", level=2)
                doc.add_paragraph(item.get("description", "-"))
                
                # Amenities
                doc.add_heading("Fasilitas / Info Lainnya", level=2)
                doc.add_paragraph(item.get("about", "-"))
                
                # Prices
                doc.add_heading("Harga & Vendor", level=2)
                prices = item.get("prices", "")
                if prices:
                    for vp in prices.split(" | "):
                        doc.add_paragraph(vp, style='List Bullet')
                else:
                    doc.add_paragraph("-")
                    
                # Photos
                doc.add_heading("Foto Tempat", level=2)
                photos = item.get("_raw_photos", "")
                if photos:
                    for ph in photos.split(" | "):
                        try:
                            headers = {'User-Agent': 'Mozilla/5.0'}
                            response = requests.get(ph, headers=headers, timeout=10)
                            if response.status_code == 200:
                                image_stream = io.BytesIO(response.content)
                                doc.add_picture(image_stream, width=Inches(4.5))
                                doc.add_paragraph() # spacing
                            else:
                                doc.add_paragraph(ph, style='List Bullet')
                        except Exception as e:
                            doc.add_paragraph(ph, style='List Bullet')
                else:
                    doc.add_paragraph("-")
                    
                doc.add_page_break()
                
            docx_file = output_file.replace('.xlsx', '.docx')
            doc.save(docx_file)
        except Exception as e:
            print(f"Gagal menyimpan ke Word: {e}")

        return True
    return False

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Google Maps Scraper untuk Hotel/Penginapan/Restoran")
    parser.add_argument("-q", "--query", type=str, required=True, help="Kata kunci pencarian")
    parser.add_argument("-n", "--number", type=int, default=10, help="Jumlah hasil maksimal yang ingin diambil (default: 10)")
    parser.add_argument("-o", "--output", type=str, default="hasil_scraping.xlsx", help="Nama file output Excel (default: hasil_scraping.xlsx)")
    
    args = parser.parse_args()
    
    success = run_scraper(args.query, args.number, args.output)
    if success:
        print(f"\nSelesai! Berhasil menyimpan data ke file '{args.output}'")
    else:
        print("\nTidak ada data yang berhasil diekstrak.")
