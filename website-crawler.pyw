import sys
import subprocess

# Auto-install required third-party dependencies before importing them
# Added 'thefuzz' for fuzzy string matching
REQUIRED_PACKAGES = {
    "requests": "requests",
    "bs4": "beautifulsoup4",
    "thefuzz": "thefuzz",
}

def install_missing_packages():
    missing = []
    for import_name, pip_name in REQUIRED_PACKAGES.items():
        try:
            __import__(import_name)
        except ImportError:
            missing.append(pip_name)

    if missing:
        print(f"Installing missing packages: {', '.join(missing)}")
        try:
            subprocess.check_call(
                [sys.executable, "-m", "pip", "install", *missing],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            print("Installation complete.")
        except subprocess.CalledProcessError as e:
            print(f"Failed to install packages: {e}")
            print("Please run manually: pip install " + " ".join(missing))
            sys.exit(1)

install_missing_packages()

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import threading
from collections import deque
from thefuzz import fuzz

class WebsiteSearcher:
    def __init__(self, root):
        self.root = root
        self.root.title("Website Keyword Searcher (Fuzzy Search Enabled)")
        self.root.geometry("850x600")
        
        self.visited_urls = set()
        self.searching = False
        
        # URL Frame
        url_frame = ttk.LabelFrame(root, text="Website URL", padding=10)
        url_frame.pack(fill="x", padx=10, pady=5)
        
        self.url_entry = ttk.Entry(url_frame, font=("Arial", 10))
        self.url_entry.pack(fill="x")
        self.url_entry.insert(0, "https://example.com")
        
        # Keyword Frame
        keyword_frame = ttk.LabelFrame(root, text="Keyword to Search", padding=10)
        keyword_frame.pack(fill="x", padx=10, pady=5)
        
        self.keyword_entry = ttk.Entry(keyword_frame, font=("Arial", 10))
        self.keyword_entry.pack(fill="x")
        
        # Options Frame
        options_frame = ttk.Frame(root)
        options_frame.pack(fill="x", padx=10, pady=5)
        
        self.case_sensitive = tk.BooleanVar()
        ttk.Checkbutton(options_frame, text="Case Sensitive", 
                       variable=self.case_sensitive).pack(side="left", padx=5)
        
        ttk.Label(options_frame, text="Max Pages:").pack(side="left", padx=5)
        self.max_pages = tk.IntVar(value=0)
        ttk.Spinbox(options_frame, from_=0, to=10000, textvariable=self.max_pages,
                   width=8).pack(side="left")
        ttk.Label(options_frame, text="(0 = unlmt)").pack(side="left", padx=(0, 15))
        
        # New: Fuzzy Threshold Option
        ttk.Label(options_frame, text="Fuzzy Match %:").pack(side="left", padx=5)
        self.fuzzy_threshold = tk.IntVar(value=80)
        ttk.Spinbox(options_frame, from_=10, to=100, textvariable=self.fuzzy_threshold,
                   width=5).pack(side="left")
        
        # Buttons Frame
        button_frame = ttk.Frame(root)
        button_frame.pack(fill="x", padx=10, pady=5)
        
        self.search_btn = ttk.Button(button_frame, text="Search", 
                                     command=self.start_search)
        self.search_btn.pack(side="left", padx=5)
        
        self.stop_btn = ttk.Button(button_frame, text="Stop", 
                                   command=self.stop_search, state="disabled")
        self.stop_btn.pack(side="left", padx=5)
        
        ttk.Button(button_frame, text="Clear Results", 
                  command=self.clear_results).pack(side="left", padx=5)
        
        # Progress Frame
        progress_frame = ttk.Frame(root)
        progress_frame.pack(fill="x", padx=10, pady=5)
        
        self.status_label = ttk.Label(progress_frame, text="Ready")
        self.status_label.pack(side="left")
        
        self.progress = ttk.Progressbar(progress_frame, mode='indeterminate')
        self.progress.pack(side="left", fill="x", expand=True, padx=10)
        
        # Results Frame
        results_frame = ttk.LabelFrame(root, text="Results", padding=10)
        results_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        self.results_text = scrolledtext.ScrolledText(results_frame, 
                                                      font=("Courier", 9),
                                                      wrap=tk.WORD)
        self.results_text.pack(fill="both", expand=True)
        
    def start_search(self):
        url = self.url_entry.get().strip()
        keyword = self.keyword_entry.get().strip()
        
        if not url or not keyword:
            messagebox.showwarning("Input Required", 
                                 "Please enter both URL and keyword")
            return
        
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url
            self.url_entry.delete(0, tk.END)
            self.url_entry.insert(0, url)
        
        self.searching = True
        self.visited_urls.clear()
        self.search_btn.config(state="disabled")
        self.stop_btn.config(state="normal")
        self.progress.start(10)
        self.results_text.delete(1.0, tk.END)
        
        thread = threading.Thread(target=self.search_website, 
                                 args=(url, keyword), daemon=True)
        thread.start()
    
    def stop_search(self):
        self.searching = False
        self.search_btn.config(state="normal")
        self.stop_btn.config(state="disabled")
        self.progress.stop()
        self.status_label.config(text="Search stopped")
    
    def clear_results(self):
        self.results_text.delete(1.0, tk.END)
        self.status_label.config(text="Ready")
    
    def search_website(self, start_url, keyword):
        base_domain = urlparse(start_url).netloc
        to_visit = deque([start_url])
        pages_with_matches = 0
        pages_searched = 0
        max_pages = self.max_pages.get()
        case_sensitive = self.case_sensitive.get()
        threshold = self.fuzzy_threshold.get()
        
        search_keyword = keyword if case_sensitive else keyword.lower()
        
        while to_visit and self.searching and (max_pages == 0 or pages_searched < max_pages):
            url = to_visit.popleft()
            
            if url in self.visited_urls:
                continue
            
            self.visited_urls.add(url)
            pages_searched += 1
            
            self.root.after(0, self.status_label.config, 
                          {"text": f"Searching... Pages: {pages_searched}, Match Pages: {pages_with_matches}"})
            
            try:
                response = requests.get(url, timeout=10, 
                                      headers={'User-Agent': 'Mozilla/5.0'})
                response.raise_for_status()
                soup = BeautifulSoup(response.text, 'html.parser')
                
                # Search for keyword in page text line by line
                page_text = soup.get_text()
                lines = page_text.split('\n')
                
                matched_lines = []
                match_count = 0
                
                for line in lines:
                    line_clean = line.strip()
                    if not line_clean:
                        continue
                        
                    check_line = line_clean if case_sensitive else line_clean.lower()
                    
                    # partial_ratio checks if a substring in check_line closely matches search_keyword
                    if fuzz.partial_ratio(search_keyword, check_line) >= threshold:
                        match_count += 1
                        matched_lines.append(line_clean)
                
                if match_count > 0:
                    pages_with_matches += 1
                    result = f"\n{'='*80}\n"
                    result += f"URL: {url}\n"
                    result += f"Fuzzy Matches Found: {match_count}\n"
                    result += f"{'-'*80}\n"
                    
                    for line in matched_lines:
                        result += f"> {line}\n"
                    
                    self.root.after(0, self.append_result, result)
                
                # Find links to continue crawling
                if max_pages == 0 or pages_searched < max_pages:
                    for link in soup.find_all('a', href=True):
                        new_url = urljoin(url, link['href'])
                        new_domain = urlparse(new_url).netloc
                        
                        if new_domain == base_domain and new_url not in self.visited_urls:
                            to_visit.append(new_url)
            
            except Exception as e:
                error_msg = f"\nError accessing {url}: {str(e)}\n"
                self.root.after(0, self.append_result, error_msg)
        
        final_msg = f"\n\n{'='*80}\n"
        final_msg += f"Search Complete!\n"
        final_msg += f"Pages searched: {pages_searched}\n"
        final_msg += f"Pages with matches: {pages_with_matches}\n"
        final_msg += f"{'='*80}\n"
        
        self.root.after(0, self.append_result, final_msg)
        self.root.after(0, self.stop_search)
    
    def append_result(self, text):
        self.results_text.insert(tk.END, text)
        self.results_text.see(tk.END)

if __name__ == "__main__":
    root = tk.Tk()
    app = WebsiteSearcher(root)
    root.mainloop()