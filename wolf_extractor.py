# wolf_extractor.py
import tkinter as tk
from tkinter import font
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk
import requests, re, os, sys, threading, csv, random, time
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
from concurrent.futures import ThreadPoolExecutor
from license_utils import get_hwid, is_license_valid, check_license, LICENSE_FILE_PATH
import PyPDF2
import tkinter.font as tkFont
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
import time
import random

hwid = get_hwid()



USER_AGENTS = [
    "Mozilla/5.0 Chrome/122.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36"
]

def get_random_proxy():
    if USE_PROXIES.get():
        if LOADED_PROXIES:
            proxy = random.choice(LOADED_PROXIES)
            print(f"[Proxy Used] {proxy}")
            return {"http": proxy, "https": proxy}
        else:
            messagebox.showwarning("Proxy Warning", "Proxy mode is ON, but no proxies are loaded.")
    return None


# === VALID TLDs ===
VALID_TLDS = {
    # Generic TLDs
    "com", "org", "net", "info", "biz", "name", "pro",

    # Sponsored TLDs
    "edu", "gov", "mil", "int", "coop", "museum", "aero", "jobs", "travel", "post",

    # Country-code TLDs (ccTLDs)
    "us", "uk", "ca", "au", "de", "fr", "in", "ng", "za", "ke", "gh", "cn", "ru", "jp", "kr", "br", "mx", "es", "it", "nl", "se", "ch", "be", "pl", "no", "fi", "ie", "nz", "hk", "sg", "ae",

    # New generic TLDs (gTLDs)
    "xyz", "top", "site", "online", "tech", "store", "app", "club", "live", "news", "today", "agency", "digital", "solutions", "center", "email", "media", "marketing", "systems", "software",

    # Professional/branding TLDs
    "dev", "ai", "io", "me", "co", "tv", "fm", "vc", "cloud", "space", "finance", "capital", "company", "support", "tools", "consulting", "engineering",

    # Social/creative
    "art", "design", "gallery", "photography", "video", "studio", "music", "band", "camera", "graphics", "fashion", "blog", "fans", "wiki",

    # Misc & niche
    "global", "group", "world", "one", "life", "zone", "network", "services", "ventures", "partners", "directory", "tips", "expert", "works", "domains", "run", "page", "link", "host", "press", "fun", "review", "buzz", "help", "bio",

    # Business/commercial
    "business", "enterprises", "industries", "limited", "ltd", "llc", "inc", "holdings", "management", "exchange", "trade", "cash", "loan", "credit", "money", "investments", "insurance", "bank", "accountant", "tax",

    # Real estate
    "house", "property", "realty", "estate", "rent", "rentals", "apartments", "villas", "homes", "land",

    # Events & booking
    "events", "tickets", "holiday", "vacations", "travel", "flights", "cruises", "tours", "hotel",

    # Legal & health
    "law", "legal", "doctor", "health", "clinic", "dental", "care", "hospital",

    # Tech & education
    "academy", "school", "college", "university", "education", "training", "institute", "institute", "science",

    # Others
    "africa", "asia", "lat", "latino", "arab", "cyou", "icu", "casa", "love", "best", "win", "men", "uno", "pink"
}


# === Load Custom Font ===
font_path = Path("Montserrat-Regular.ttf")
if font_path.exists():
    tkFont.Font(family="Montserrat", size=10, name="Montserrat")

# === CONFIG ===
APP_ICON = "wolf_icon.ico"
API_KEY_FILE = "serper.key"
SERPER_API_KEY = ""

def load_api_key():
    global SERPER_API_KEY
    if os.path.exists(API_KEY_FILE):
        with open(API_KEY_FILE, "r") as f:
            SERPER_API_KEY = f.read().strip()

def save_api_key(new_key):
    with open(API_KEY_FILE, "w") as f:
        f.write(new_key)
    load_api_key()
# === LICENSE CHECK ===
def get_hwid():
    import platform
    return platform.node()

def prompt_license_window():
    prompt_root = tk.Tk()
    prompt_root.withdraw()
    file_path = filedialog.askopenfilename(title="Select Your License File", filetypes=[("License JSON", "*.json")])
    prompt_root.destroy()
    if file_path:
        try:
            os.makedirs(os.path.dirname(LICENSE_FILE_PATH), exist_ok=True)
            with open(file_path, "r") as src, open(LICENSE_FILE_PATH, "w") as dst:
                dst.write(src.read())
            if check_license(current_hwid=get_hwid()):
                return True
        except Exception as e:
            messagebox.showerror("License Error", f"Error: {e}")
    messagebox.showerror("License Invalid", "Could not validate your license key. Exiting...")
    return False

if not is_license_valid(current_hwid=get_hwid())[0]:
    if not prompt_license_window():
        sys.exit()

# === PRELOADER ===
def show_preloader():
    splash = tk.Tk()
    splash.overrideredirect(True)
    splash.configure(bg="#1e1e1e")
    splash.geometry("400x300+500+200")
    try:
        logo = Image.open(APP_ICON).resize((100, 100))
        logo_img = ImageTk.PhotoImage(logo)
        logo_label = tk.Label(splash, image=logo_img, bg="#1e1e1e")
        logo_label.image = logo_img
        logo_label.pack(pady=(60, 10))
    except:
        tk.Label(splash, text="🐺", font=("Montserrat", 48), bg="#1e1e1e", fg="white").pack(pady=(60, 10))
    tk.Label(splash, text="Wolf Extractor", font=("Montserrat", 16, "bold"), fg="white", bg="#1e1e1e").pack()
    splash.after(3000, splash.destroy)
    splash.mainloop()

show_preloader()
load_api_key()

# === APP WINDOW ===
app = tk.Tk()
app.title("Wolf Extractor")
app.configure(bg="#1e1e1e")
app.geometry("1100x720")
app.iconbitmap(APP_ICON)


USE_PROXIES = tk.BooleanVar(value=False)
LOADED_PROXIES = []

def load_proxies_from_file():
    global LOADED_PROXIES
    file_path = filedialog.askopenfilename(title="Select Proxy List (.txt)", filetypes=[("Text Files", "*.txt")])
    if not file_path:
        return
    try:
        with open(file_path, "r") as f:
            LOADED_PROXIES = [line.strip() for line in f if line.strip()]
        messagebox.showinfo("Success", f"Loaded {len(LOADED_PROXIES)} proxies.")
    except Exception as e:
        messagebox.showerror("Proxy Load Error", f"Failed to load proxies:\n{e}")


# === MENU ===
menu_bar = tk.Menu(app, bg="#333", fg="white")

def show_api_settings():
    settings = tk.Toplevel(app)
    settings.title("API Settings")
    settings.configure(bg="#1e1e1e")
    settings.iconbitmap(APP_ICON)
    settings.geometry("400x280")

    tk.Label(settings, text="Enter API Key", font=("Montserrat", 10, "bold"), fg="white", bg="#1e1e1e").pack(pady=(10, 3))
    key_var = tk.StringVar(value=SERPER_API_KEY)
    entry = tk.Entry(settings, textvariable=key_var, width=40, bg="#2b2b2b", fg="white", relief="flat", highlightthickness=1, highlightbackground="#444", font=("Montserrat", 10))
    entry.pack(pady=5, ipady=6)

    tk.Label(settings, text="Proxy IP (optional)", bg="#1e1e1e", fg="white", font=("Montserrat", 9)).pack(pady=(10, 0))
    proxy_ip = tk.Entry(settings, width=40, bg="#2b2b2b", fg="white", relief="flat", font=("Montserrat", 10))
    proxy_ip.pack(pady=5, ipady=6)

    def save():
        save_api_key(entry.get())
        messagebox.showinfo("Saved", "Settings saved.")
        settings.destroy()

    tk.Button(settings, text="Save", command=save, bg="#444", fg="white", relief="flat", padx=10, pady=6).pack(pady=10)

# === Add to menu
menu_bar.add_command(label="Home")
menu_bar.add_command(label="API Settings", command=show_api_settings)
menu_bar.add_command(label="Load Proxy List", command=load_proxies_from_file)  # 🔥 NEW TAB HERE
app.config(menu=menu_bar)


# === LOGO & HEADER ===
try:
    logo_img = ImageTk.PhotoImage(Image.open(APP_ICON).resize((50, 50)))
    tk.Label(app, image=logo_img, bg="#1e1e1e").pack(pady=(5, 0))
except:
    tk.Label(app, text="🐺", font=("Montserrat", 36), bg="#1e1e1e", fg="white").pack()

tk.Label(app, text="Wolf Extractor", font=("Montserrat", 14, "bold"), fg="#ffffff", bg="#1e1e1e").pack(pady=(0, 5))

# === INPUT FIELDS ===
input_frame = tk.Frame(app, bg="#1e1e1e")
input_frame.pack(pady=5)
social_media_mode = tk.BooleanVar(value=False)

# === INPUT FIELDS ===
input_frame = tk.Frame(app, bg="#1e1e1e")
input_frame.pack(pady=5)

def create_labeled_input(label_text):
    frame = tk.Frame(input_frame, bg="#1e1e1e")
    tk.Label(frame, text=label_text, fg="white", bg="#1e1e1e", font=("Montserrat", 9)).pack(anchor="w")
    entry = tk.Entry(frame, width=30, bg="#2b2b2b", fg="white", relief="flat", highlightthickness=1, highlightbackground="#555", font=("Montserrat", 10))
    entry.pack(padx=5, pady=5, ipady=6)
    frame.pack(side="left", padx=8)
    return entry

keyword_entry = create_labeled_input("Keyword")
location_entry = create_labeled_input("Location")
url_entry = create_labeled_input("Website URL (optional)")

# ✅ No error now — social_media_mode is defined above
tk.Checkbutton(
    input_frame,
    text="Social Media Mode",
    variable=social_media_mode,
    bg="#1e1e1e",
    fg="white",
    activebackground="#1e1e1e",
    activeforeground="white",
    selectcolor="#1e1e1e",
    font=("Montserrat", 9)
).pack(side="left", padx=10)

tk.Checkbutton(
    input_frame,
    text="Use Proxy",
    variable=USE_PROXIES,
    bg="#1e1e1e",
    fg="white",
    activebackground="#1e1e1e",
    activeforeground="white",
    selectcolor="#1e1e1e",
    font=("Montserrat", 9)
).pack(side="left", padx=10)


# === ENGINE DROPDOWN ===
search_engine_var = tk.StringVar(value="Serper")
engine_frame = tk.Frame(input_frame, bg="#1e1e1e")
tk.Label(engine_frame, text="Engine", fg="white", bg="#1e1e1e", font=("Montserrat", 9)).pack(anchor="w")
engine_dropdown = ttk.Combobox(engine_frame, textvariable=search_engine_var,
    values=["Bing", "Yahoo", "Serper", "Serper + Bing", "DuckDuckGo"],
    state="readonly", width=20, font=("Montserrat", 9))
engine_dropdown.pack(padx=5, pady=3, ipady=4)
engine_frame.pack(side="left", padx=10)

# === SEARCH STATE ===
stop_search = False
found_emails = set()

def stop_scraping():
    global stop_search
    stop_search = True
    status_var.set("Status: Stopped")

# === BUTTON CONTROLS ===
button_frame = tk.Frame(app, bg="#1e1e1e")
button_frame.pack(pady=10)
btn_style = {
    "fg": "white", "relief": "flat", "padx": 10, "pady": 6,
    "bd": 0, "highlightthickness": 0, "font": ("Montserrat", 10, "bold"),
    "width": 12
}

tk.Button(button_frame, text="Search", command=lambda: threading.Thread(target=threaded_search, daemon=True).start(), bg="#006400", **btn_style).pack(side="left", padx=10)
tk.Button(button_frame, text="Stop", command=stop_scraping, bg="#800000", **btn_style).pack(side="left", padx=10)

# === SAVE RESULTS FUNCTION ===
def save_results():
    if not found_emails:
        messagebox.showinfo("No Results", "There are no results to save.")
        return

    file_path = filedialog.asksaveasfilename(
        defaultextension=".csv",
        filetypes=[("CSV File", "*.csv"), ("Text File", "*.txt")]
    )

    if not file_path:
        return

    ext = os.path.splitext(file_path)[1].lower()

    try:
        if ext == ".txt":
            with open(file_path, "w", encoding="utf-8") as f:
                for row in results_tree.get_children():
                    values = results_tree.item(row)['values']
                    f.write(f"{values[0]} | {values[1]} | {values[2]} | {values[3]} | {values[4]} | {values[5]}\n")
            debug_output.insert(tk.END, f"[✔] Saved as TXT: {file_path}\n")

        else:  # default to CSV
            with open(file_path, "w", newline='', encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["Email", "Source URL", "Keyword", "Phone", "Title", "Country"])
                for row in results_tree.get_children():
                    writer.writerow(results_tree.item(row)['values'])
            debug_output.insert(tk.END, f"[✔] Saved as CSV: {file_path}\n")

    except Exception as e:
        messagebox.showerror("Save Error", f"Failed to save file:\n{e}")


tk.Button(button_frame, text="Save", command=save_results, bg="#444", **btn_style).pack(side="left", padx=10)

# === STATUS & OUTPUT ===
status_var = tk.StringVar(value="Status: Idle")
tk.Label(app, textvariable=status_var, fg="#ccc", bg="#1e1e1e", font=("Montserrat", 10, "italic")).pack()
total_label = tk.Label(app, text="Total: 0", fg="#90ee90", bg="#1e1e1e", font=("Montserrat", 10, "bold"))
total_label.pack()

columns = ("Email", "Source URL", "Keyword", "Phone", "Title", "Country")
results_tree = ttk.Treeview(app, columns=columns, show="headings")

for col in columns:
    results_tree.heading(col, text=col)
    if col == "Source URL":
        results_tree.column(col, width=300)
    elif col == "Email":
        results_tree.column(col, width=220)
    elif col == "Phone":
        results_tree.column(col, width=140)
    else:
        results_tree.column(col, width=180)

results_tree.pack(fill="both", expand=True, pady=10)

debug_output = tk.Text(app, height=6, bg="#121212", fg="#0f0", font=("Courier", 10))
debug_output.pack(fill="x")

# === FOOTER ===
tk.Label(app, text="Copyright 2025 | Corporategates. D. S.",
         bg="#1e1e1e", fg="#888", font=("Montserrat", 9)).pack(pady=5)



def get_headers():
    return {
        "User-Agent": random.choice(USER_AGENTS),
        "Connection": "keep-alive"
    }


def search_links_serper(query, max_results=100):
    if not SERPER_API_KEY:
        messagebox.showwarning("API Key Missing", "Please enter your Serper API key in API Settings.")
        return []
    url = "https://google.serper.dev/search"
    headers = {"X-API-KEY": SERPER_API_KEY, "Content-Type": "application/json"}
    all_links = set()
    for start in range(0, max_results, 50):
        try:
            data = {"q": query, "num": 10, "start": start}
            res = requests.post(url, headers=headers, json=data, timeout=8)
            res.raise_for_status()
            results = res.json()
            new_links = [r["link"] for r in results.get("organic", []) if r.get("link")]
            all_links.update(new_links)
            if len(new_links) < 10: break
            time.sleep(random.uniform(0.4, 0.8))
        except: break
    return list(all_links)

def search_links_bing_scrape(query, max_results=300):
    links, count = set(), 0
    while count < max_results:
        url = f"https://www.bing.com/search?q={requests.utils.quote(query)}&first={count + 1}"
        try:
            res = requests.get(
                url,
                headers=get_headers(),
                proxies=get_random_proxy(),
                timeout=8
            )
            res.raise_for_status()
            soup = BeautifulSoup(res.text, "html.parser")
            results = soup.find_all("li", class_="b_algo")
            for item in results:
                a_tag = item.find("a", href=True)
                if a_tag and a_tag["href"].startswith("http"):
                    links.add(a_tag["href"])
                    count += 1
                    if count >= max_results: break
            time.sleep(random.uniform(0.3, 0.6))
        except Exception as e:
            print(f"[ERROR] Bing scrape failed: {e}")
            break
    return list(links)

def search_links_duckduckgo_scrape(query, max_results=100):
    links, count = set(), 0
    headers = get_headers()
    session = requests.Session()
    next_form_data = None
    url = "https://html.duckduckgo.com/html/"

    while count < max_results:
        try:
            data = next_form_data or {"q": query}
            res = session.post(
                url,
                data=data,
                headers=headers,
                proxies=get_random_proxy(),
                timeout=10
            )
            res.raise_for_status()
            soup = BeautifulSoup(res.text, "html.parser")

            results = soup.select("a.result__a")
            for a_tag in results:
                href = a_tag['href']
                if href.startswith("http"):
                    links.add(href)
                    count += 1
                    if count >= max_results:
                        break

            # Try to extract the "next" form for pagination
            next_form = soup.find("form", {"class": "search--adv"})
            if not next_form or not next_form.find("input", {"name": "s"}):
                break  # no further pagination
            next_form_data = {inp["name"]: inp.get("value", "") for inp in next_form.find_all("input")}

            time.sleep(random.uniform(1.0, 1.5))
        except Exception as e:
            print(f"[ERROR] DuckDuckGo scrape failed: {e}")
            break

    return list(links)

def search_links_yahoo(query, max_results=50):
    headers = get_headers()
    links = set()
    for i in range(0, max_results, 10):
        url = f"https://search.yahoo.com/search?p={requests.utils.quote(query)}&b={i+1}"
        try:
            r = requests.get(url, headers=headers, timeout=10, proxies=get_random_proxy())
            if r.status_code != 200:
                print(f"Non-200 status code: {r.status_code} for {url}")
                continue
            soup = BeautifulSoup(r.text, "html.parser")

            # Find result containers (adjust selector if needed)
            results = soup.select("div#web > ol > li")  # Yahoo results are often in this list
            if not results:
                print("No results container found")
            for res in results:
                a_tag = res.find('a', href=True)
                if a_tag:
                    href = a_tag['href']
                    # Filter out Yahoo internal links
                    if "yahoo.com" not in href and href.startswith("http"):
                        links.add(href)

            time.sleep(0.5)
        except Exception as e:
            print(f"Exception occurred: {e}")
            continue
    return list(links)


# === UTILITIES: Extract Phone and Country ===
def extract_emails(text):
    all_emails = re.findall(r"\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.(\w{2,})\b", text)
    emails = re.findall(r"\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.\w{2,}\b", text)

    valid = []
    for i, email in enumerate(emails):
        domain = all_emails[i].lower()
        if domain in VALID_TLDS:
            valid.append(email)
    return list(set(valid))


def extract_obfuscated_emails(text):
    patterns = [r"[a-zA-Z0-9_.+-]+ \(at\) [a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+", r"[a-zA-Z0-9_.+-]+\[at\][a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+"]
    emails = []
    for p in patterns:
        for m in re.findall(p, text, re.IGNORECASE):
            email = m.replace("(at)", "@").replace("[at]", "@").replace(" ", "").replace("dot", ".")
            emails.append(email)
    return list(set(emails))


def extract_emails_from_pdf(pdf_path):
    emails_found = set()
    try:
        import PyPDF2
        with open(pdf_path, "rb") as f:
            reader = PyPDF2.PdfReader(f)
            for page in reader.pages:
                text = page.extract_text()
                if text:
                    emails = extract_emails_from_text(text)
                    emails_found.update(emails)
    except Exception as e:
        print(f"[PDF ERROR] {e}")
    return list(emails_found)

def safe_request(url):
    try:
        if url.lower().endswith(".pdf"):
            response = requests.get(url, headers=get_headers(), timeout=10, proxies=get_random_proxy())
            pdf_path = "temp_download.pdf"
            with open(pdf_path, "wb") as f:
                f.write(response.content)

            emails = extract_emails_from_pdf(pdf_path)
            os.remove(pdf_path)
            return "\n".join(emails)  # Fake HTML for consistency

        elif url.lower().endswith(".png") or url.lower().endswith(".jpg") or url.lower().endswith(".jpeg"):
            return ""  # Skip image extraction (but don’t crash or flag)

        else:
            response = requests.get(url, headers=get_headers(), timeout=10, proxies=get_random_proxy())

            if "text/html" in response.headers.get("Content-Type", ""):
                return response.text
            return ""

    except Exception as e:
        debug_output.insert(tk.END, f"[ERROR] Failed to fetch {url}: {e}\n")
        debug_output.see(tk.END)
        return ""


def crawl_all_pages(start_url, max_pages=50):
    visited = set()
    to_visit = [start_url]
    domain = urlparse(start_url).netloc
    collected_urls = []

    while to_visit and len(collected_urls) < max_pages:
        url = to_visit.pop(0)
        if url in visited:
            continue

        try:
            response = requests.get(url, headers=get_headers(), timeout=10, proxies=get_random_proxy())

            if "text/html" not in response.headers.get("Content-Type", ""):
                continue
            soup = BeautifulSoup(response.text, "html.parser")
            visited.add(url)
            collected_urls.append(url)

            for link_tag in soup.find_all("a", href=True):
                href = link_tag.get("href")
                full_url = urljoin(url, href)
                if urlparse(full_url).netloc == domain and full_url not in visited and full_url.startswith("http"):
                    to_visit.append(full_url)

        except Exception as e:
            debug_output.insert(tk.END, f"[ERROR] Failed to crawl {url}: {e}\n")
            debug_output.see(tk.END)

    return collected_urls

def extract_phone_numbers(text):
    return re.findall(r"\+?\d[\d\s\-()]{7,}\d", text)

def extract_country(text):
    countries = [
        "Afghanistan", "Albania", "Algeria", "Andorra", "Angola", "Antigua and Barbuda",
        "Argentina", "Armenia", "Australia", "Austria", "Azerbaijan", "Bahamas",
        "Bahrain", "Bangladesh", "Barbados", "Belarus", "Belgium", "Belize", "Benin",
        "Bhutan", "Bolivia", "Bosnia and Herzegovina", "Botswana", "Brazil", "Brunei",
        "Bulgaria", "Burkina Faso", "Burundi", "Cabo Verde", "Cambodia", "Cameroon",
        "Canada", "Central African Republic", "Chad", "Chile", "China", "Colombia",
        "Comoros", "Congo (Brazzaville)", "Congo (Kinshasa)", "Costa Rica", "Croatia",
        "Cuba", "Cyprus", "Czech Republic", "Denmark", "Djibouti", "Dominica",
        "Dominican Republic", "Ecuador", "Egypt", "El Salvador", "Equatorial Guinea",
        "Eritrea", "Estonia", "Eswatini", "Ethiopia", "Fiji", "Finland", "France",
        "Gabon", "Gambia", "Georgia", "Germany", "Ghana", "Greece", "Grenada",
        "Guatemala", "Guinea", "Guinea-Bissau", "Guyana", "Haiti", "Honduras",
        "Hungary", "Iceland", "India", "Indonesia", "Iran", "Iraq", "Ireland", "Israel",
        "Italy", "Jamaica", "Japan", "Jordan", "Kazakhstan", "Kenya", "Kiribati",
        "Kuwait", "Kyrgyzstan", "Laos", "Latvia", "Lebanon", "Lesotho", "Liberia",
        "Libya", "Liechtenstein", "Lithuania", "Luxembourg", "Madagascar", "Malawi",
        "Malaysia", "Maldives", "Mali", "Malta", "Marshall Islands", "Mauritania",
        "Mauritius", "Mexico", "Micronesia", "Moldova", "Monaco", "Mongolia",
        "Montenegro", "Morocco", "Mozambique", "Myanmar", "Namibia", "Nauru", "Nepal",
        "Netherlands", "New Zealand", "Nicaragua", "Niger", "Nigeria", "North Korea",
        "North Macedonia", "Norway", "Oman", "Pakistan", "Palau", "Palestine",
        "Panama", "Papua New Guinea", "Paraguay", "Peru", "Philippines", "Poland",
        "Portugal", "Qatar", "Romania", "Russia", "Rwanda", "Saint Kitts and Nevis",
        "Saint Lucia", "Saint Vincent and the Grenadines", "Samoa", "San Marino",
        "Sao Tome and Principe", "Saudi Arabia", "Senegal", "Serbia", "Seychelles",
        "Sierra Leone", "Singapore", "Slovakia", "Slovenia", "Solomon Islands",
        "Somalia", "South Africa", "South Korea", "South Sudan", "Spain", "Sri Lanka",
        "Sudan", "Suriname", "Sweden", "Switzerland", "Syria", "Taiwan", "Tajikistan",
        "Tanzania", "Thailand", "Timor-Leste", "Togo", "Tonga", "Trinidad and Tobago",
        "Tunisia", "Turkey", "Turkmenistan", "Tuvalu", "Uganda", "Ukraine",
        "United Arab Emirates", "United Kingdom", "United States", "Uruguay",
        "Uzbekistan", "Vanuatu", "Vatican City", "Venezuela", "Vietnam", "Yemen",
        "Zambia", "Zimbabwe"
    ]
    for country in countries:
        if country.lower() in text.lower():
            return country
    return ""


def extract_title(text):
    match = re.search(r"<title>(.*?)</title>", text, re.IGNORECASE | re.DOTALL)
    return match.group(1).strip() if match else ""

# === PROCESS A SINGLE URL ===
def process_url(url, keyword):
    if stop_search:
        return

    html = safe_request(url)
    if not html:
        return

    emails = list(set(extract_emails(html) + extract_obfuscated_emails(html)))
    phones = extract_phone_numbers(html)
    country = extract_country(html)
    title = extract_title(html)

    added = 0
    for email in emails:
        if email not in found_emails:
            phone = phones[0] if phones else ""
            results_tree.insert("", "end", values=(email, url, keyword, phone, title, country))
            found_emails.add(email)
            added += 1

    debug_output.insert(tk.END, f"[✓] {url} | New: {added}\n")
    debug_output.see(tk.END)
    total_label.config(text=f"Total: {len(found_emails)}")

# === MAIN SEARCH FLOW ===
def threaded_search():
    global stop_search, found_emails
    stop_search, found_emails = False, set()
    status_var.set("Status: Running...")

    keyword = keyword_entry.get().strip()
    location = location_entry.get().strip()
    custom_url = url_entry.get().strip()
    search_term = f"{keyword} {location}".strip()

    if social_media_mode.get():
        social_sites = [
            "site:linkedin.com",
            "site:facebook.com",
            "site:twitter.com",
            "site:instagram.com",
            "site:youtube.com",
            "site:behance.net"
        ]
        search_term += " " + " OR ".join(social_sites)
        debug_output.insert(tk.END, "[✔] Social Media Mode ON: Searching public profiles...\n")
        debug_output.see(tk.END)
        app.update()

    results_tree.delete(*results_tree.get_children())
    debug_output.delete("1.0", tk.END)
    total_label.config(text="Total: 0")

    urls = []
    engine = search_engine_var.get().lower()

    if "social media" in engine:
        if not custom_url:
            debug_output.insert(tk.END, "❗ Please enter a specific URL for Social Media Mode.\n")
            status_var.set("Status: Idle")
            return
        urls = crawl_all_pages(custom_url)
    else:
        if custom_url:
            urls = crawl_all_pages(custom_url)
        else:
            if engine == "serper":
                debug_output.insert(tk.END, "🔍 Searching Serper...\n")
                debug_output.see(tk.END)
                app.update()
                urls += search_links_serper(search_term)

            elif engine == "bing":
                debug_output.insert(tk.END, "🔍 Searching Bing...\n")
                debug_output.see(tk.END)
                app.update()
                urls += search_links_bing_scrape(search_term)

            elif engine == "yahoo":
                debug_output.insert(tk.END, "🔍 Searching Yahoo...\n")
                debug_output.see(tk.END)
                app.update()
                urls += search_links_yahoo(search_term)

            elif engine == "serper + bing":
                debug_output.insert(tk.END, "🔍 Searching Serper & Bing...\n")
                debug_output.see(tk.END)
                app.update()
                urls += list(set(
                    search_links_serper(search_term) + search_links_bing_scrape(search_term)
                ))

            elif engine == "duckduckgo":
                debug_output.insert(tk.END, "🔍 Searching DuckDuckGo...\n")
                debug_output.see(tk.END)
                app.update()
                urls += search_links_duckduckgo_scrape(search_term)

    if not urls:
        debug_output.insert(tk.END, "⚠ No results or invalid engine selected.\n")
        status_var.set("Status: Idle")
        return

    debug_output.insert(tk.END, f"[✔] Found {len(urls)} links. Processing...\n")
    debug_output.see(tk.END)
    app.update()

    with ThreadPoolExecutor(max_workers=10) as executor:
        future_to_url = {executor.submit(process_url, url, keyword): url for url in urls}
        for future in as_completed(future_to_url):
            try:
                future.result()
            except Exception as e:
                debug_output.insert(tk.END, f"[ERROR] Processing failed: {e}\n")
                debug_output.see(tk.END)

    status_var.set("Status: Completed")

# === VPN / PROXY SETTINGS ===
proxy_config = {
    "ip": "",
    "port": "",
    "username": "",
    "password": ""
}

def show_proxy_settings():
    settings = tk.Toplevel(app)
    settings.title("Proxy Settings")
    settings.configure(bg="#1e1e1e")
    settings.iconbitmap(APP_ICON)
    settings.geometry("400x300")

    fields = [
        ("Proxy IP", "ip"),
        ("Port", "port"),
        ("Username", "username"),
        ("Password", "password")
    ]

    entries = {}

    for label, key in fields:
        tk.Label(settings, text=label, bg="#1e1e1e", fg="white", font=("Montserrat", 10, "bold")).pack(pady=(10, 0))
        entry = tk.Entry(settings, width=40, bg="#2b2b2b", fg="white", relief="flat", highlightthickness=1,
                         highlightbackground="#444", font=("Montserrat", 10))
        entry.insert(0, proxy_config.get(key, ""))
        entry.pack(pady=5, ipady=4)
        entries[key] = entry

    def save_proxy():
        for key in proxy_config:
            proxy_config[key] = entries[key].get().strip()
        messagebox.showinfo("Proxy Settings", "Proxy settings saved.")
        settings.destroy()

    tk.Button(settings, text="Save", command=save_proxy, bg="#444", fg="white", relief="flat",
              padx=10, pady=6).pack(pady=20)

# Update Menu with Proxy
menu_bar.add_command(label="Proxy Settings", command=show_proxy_settings)

# === Requests with Proxy Support ===
def get_proxies():
    if proxy_config["ip"] and proxy_config["port"]:
        proxy_url = f"http://{proxy_config['ip']}:{proxy_config['port']}"
        if proxy_config["username"] and proxy_config["password"]:
            proxy_url = f"http://{proxy_config['username']}:{proxy_config['password']}@{proxy_config['ip']}:{proxy_config['port']}"
        return {"http": proxy_url, "https": proxy_url}
    return None

def safe_request(url):
    try:
        r = requests.get(url, headers=get_headers(), timeout=10, proxies=get_random_proxy())
        r.raise_for_status()
        return r.text
    except Exception as e:
        debug_output.insert(tk.END, f"[ERROR] Failed to fetch: {url} -> {e}\n")
        debug_output.see(tk.END)
        return ""

# === Start Main App ===
app.mainloop()
