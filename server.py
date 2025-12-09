import os
import sys
import time
import asyncio
import threading
import queue
import webbrowser
import ssl
import socket
from functools import partial
from http.server import HTTPServer, SimpleHTTPRequestHandler
from tkinter import Tk, scrolledtext, Button, Label, Entry, StringVar, ttk, messagebox, filedialog, Checkbutton, BooleanVar
from tkinter.constants import BOTH, END, N, S, E, W


def resource_path(relative_path):
    """ Get absolute path to resource """
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")

    return os.path.join(base_path, relative_path)

class HTTPRequestHandler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        """Override to capture log messages for our GUI"""
        message = f"{self.log_date_time_string()} - {self.address_string()} - {format % args}\n"
        log_queue.put(message)

class HTTPServerThread(threading.Thread):
    def __init__(self, host, port, directory, use_https=False, cert_file=None, key_file=None):
        super().__init__(daemon=True)
        self.host = host
        self.port = port
        self.directory = directory
        self.use_https = use_https
        self.cert_file = cert_file
        self.key_file = key_file
        self.server = None
        self.protocol = "https" if use_https else "http"

    def run(self):
        os.chdir(self.directory)
        server_address = (self.host, self.port)
        self.server = HTTPServer(server_address, HTTPRequestHandler)
        
        if self.use_https and self.cert_file and os.path.exists(self.cert_file):
            key_file = self.key_file if self.key_file and os.path.exists(self.key_file) else self.cert_file
            try:
                context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
                context.load_cert_chain(certfile=self.cert_file, keyfile=key_file)
                self.server.socket = context.wrap_socket(self.server.socket, server_side=True)
                log_queue.put(f"HTTPS server started at https://{self.host}:{self.port}\n")
            except Exception as e:
                log_queue.put(f"Failed to start HTTPS server: {str(e)}\n")
                return
        else:
            log_queue.put(f"HTTP server started at http://{self.host}:{self.port}\n")
            
        self.server.serve_forever()

    def stop(self):
        if self.server:
            self.server.shutdown()
            self.server.server_close()
            log_queue.put(f"{self.protocol.upper()} server stopped\n")

class HTTPServerGUI:
    def get_network_interfaces(self):
        """Get all available network interfaces and their IP addresses using socket"""
        interfaces = []
        try:
            # Get hostname and all associated IPs
            hostname = socket.gethostname()
            # Get all IPs associated with the hostname
            ip_list = socket.getaddrinfo(hostname, None, socket.AF_INET)
            # Extract unique IPs
            unique_ips = set(ip[4][0] for ip in ip_list)
            
            for ip in unique_ips:
                if ip != '127.0.0.1':  # Skip localhost
                    interfaces.append((f"{ip} (Network)", ip))
        except Exception as e:
            log_queue.put(f"Error getting network interfaces: {e}\n")
        
        # Add localhost and all interfaces options
        interfaces.insert(0, ("Localhost (127.0.0.1)", "127.0.0.1"))
        interfaces.append(("All Interfaces (0.0.0.0)", "0.0.0.0"))
        return interfaces

    def __init__(self, root):
        self.root = root
        self.root.title("Python HTTP/HTTPS Server - Developed By: Jean-Claude (.Com)")
        self.root.geometry("1000x700")
        
        # Set window icon
        try:
            icon_path = resource_path('icon.ico')
            self.root.iconbitmap(icon_path)
        except Exception as e:
            log_queue.put(f"Could not load window icon: {e}\n")
        
        # Server control variables
        self.server_thread = None
        self.is_running = False
        self.host_var = StringVar(value="0.0.0.0")
        self.port_var = StringVar(value="8000")
        self.directory_var = StringVar(value=os.getcwd())
        self.use_https = BooleanVar(value=False)
        self.cert_file = StringVar(value="")
        self.key_file = StringVar(value="")
        self.use_ssl_fields_visible = False
        
        # Network interfaces
        self.network_interfaces = self.get_network_interfaces()
        self.ip_mapping = {iface[0]: iface[1] for iface in self.network_interfaces}
        
        self.setup_ui()
        self.update_log_display()
        
    def setup_ui(self):
        # Top frame for controls
        control_frame = ttk.Frame(self.root, padding="10")
        control_frame.pack(fill="x")
        
        # Directory selection
        ttk.Label(control_frame, text="Directory:").grid(row=0, column=0, sticky=W, padx=5, pady=5)
        dir_entry = ttk.Entry(control_frame, textvariable=self.directory_var, width=50)
        dir_entry.grid(row=0, column=1, padx=5, pady=5, sticky=W+E)
        ttk.Button(control_frame, text="Browse...", command=self.browse_directory).grid(row=0, column=2, padx=5, pady=5)
        
        # Host and port
        ttk.Label(control_frame, text="Host:").grid(row=1, column=0, sticky=W, padx=5, pady=5)
        
        # Create a frame for host selection
        host_frame = ttk.Frame(control_frame)
        host_frame.grid(row=1, column=1, sticky=W+E, padx=5, pady=5)
        
        # Host entry
        host_entry = ttk.Entry(host_frame, textvariable=self.host_var, width=20)
        host_entry.pack(side='left', fill='x', expand=True)
        
        # Host dropdown
        host_dropdown = ttk.Combobox(host_frame, values=[iface[0] for iface in self.network_interfaces], width=25)
        host_dropdown.pack(side='left', padx=(5, 0))
        
        # Set default selection to "All Interfaces"
        if self.network_interfaces:
            host_dropdown.current(len(self.network_interfaces) - 1)
            
        # Update host_var when dropdown selection changes
        def on_host_select(event):
            selected_text = host_dropdown.get()
            if selected_text in self.ip_mapping:
                self.host_var.set(self.ip_mapping[selected_text])
        
        host_dropdown.bind('<<ComboboxSelected>>', on_host_select)
        
        # Port
        ttk.Label(control_frame, text="Port:").grid(row=1, column=2, sticky=W, padx=5, pady=5)
        ttk.Entry(control_frame, textvariable=self.port_var, width=10).grid(row=1, column=3, sticky=W, padx=5, pady=5)
        
        # SSL/TLS configuration
        ttk.Label(control_frame, text="SSL/TLS:").grid(row=2, column=0, sticky=W, padx=5, pady=5)
        ttk.Checkbutton(control_frame, text="Use HTTPS", variable=self.use_https, 
                       command=self.toggle_ssl_fields).grid(row=2, column=1, sticky=W, padx=5, pady=5)
        
        # SSL Certificate fields (initially hidden)
        self.cert_frame = ttk.Frame(control_frame)
        self.cert_frame.grid(row=3, column=0, columnspan=7, sticky=W+E, padx=5, pady=5)
        
        ttk.Label(self.cert_frame, text="Certificate:").grid(row=0, column=0, sticky=W, padx=5, pady=2)
        ttk.Entry(self.cert_frame, textvariable=self.cert_file, width=50).grid(row=0, column=1, padx=5, pady=2, sticky=W+E)
        ttk.Button(self.cert_frame, text="Browse...", command=lambda: self.browse_file(self.cert_file, [("PEM files", "*.pem"), ("All files", "*.*")])).grid(row=0, column=2, padx=5, pady=2)
        
        ttk.Label(self.cert_frame, text="Private Key:").grid(row=1, column=0, sticky=W, padx=5, pady=2)
        ttk.Entry(self.cert_frame, textvariable=self.key_file, width=50).grid(row=1, column=1, padx=5, pady=2, sticky=W+E)
        ttk.Button(self.cert_frame, text="Browse...", command=lambda: self.browse_file(self.key_file, [("Key files", "*.key"), ("PEM files", "*.pem"), ("All files", "*.*")])).grid(row=1, column=2, padx=5, pady=2)
        
        # Control buttons
        self.start_button = ttk.Button(control_frame, text="Start Server", command=self.toggle_server)
        self.start_button.grid(row=4, column=0, columnspan=7, pady=10)
        
        button_frame = ttk.Frame(control_frame)
        button_frame.grid(row=5, column=0, columnspan=7, pady=5)
        
        ttk.Button(button_frame, text="Open in Browser", command=self.open_in_browser).pack(side='left', padx=5)
        ttk.Button(button_frame, text="Generate Self-Signed Cert", command=self.generate_self_signed_cert).pack(side='left', padx=5)
        ttk.Button(button_frame, text="Clear Logs", command=self.clear_logs).pack(side='left', padx=5)
        
        # Log display
        log_frame = ttk.LabelFrame(self.root, text="Server Logs", padding="10")
        log_frame.pack(fill=BOTH, expand=True, padx=10, pady=5)
        
        self.log_display = scrolledtext.ScrolledText(log_frame, wrap="word", state='disabled')
        self.log_display.pack(fill=BOTH, expand=True)
        
        # Status bar
        self.status_var = StringVar(value="Server is stopped")
        status_bar = ttk.Label(self.root, textvariable=self.status_var, relief="sunken", anchor=W)
        status_bar.pack(fill="x", side="bottom", padx=10, pady=5)
        
        # Configure grid weights
        control_frame.columnconfigure(1, weight=1)
        
    def browse_directory(self):
        directory = filedialog.askdirectory(initialdir=self.directory_var.get())
        if directory:
            self.directory_var.set(directory)
            
    def toggle_server(self):
        if self.is_running:
            self.stop_server()
        else:
            self.start_server()
            
    def toggle_ssl_fields(self):
        if self.use_ssl_fields_visible != self.use_https.get():
            self.use_ssl_fields_visible = self.use_https.get()
            if self.use_ssl_fields_visible:
                self.cert_frame.grid()
            else:
                self.cert_frame.grid_remove()
    
    def browse_file(self, var, filetypes):
        filename = filedialog.askopenfilename(filetypes=filetypes)
        if filename:
            var.set(filename)
    
    def generate_self_signed_cert(self):
        try:
            import datetime
            from cryptography import x509
            from cryptography.x509.oid import NameOID
            from cryptography.hazmat.primitives import hashes
            from cryptography.hazmat.primitives.asymmetric import rsa
            from cryptography.hazmat.primitives import serialization
            
            # Generate private key
            key = rsa.generate_private_key(
                public_exponent=65537,
                key_size=2048,
            )
            
            # Generate certificate
            subject = issuer = x509.Name([
                x509.NameAttribute(NameOID.COUNTRY_NAME, "US"),
                x509.NameAttribute(NameOID.STATE_OR_PROVINCE_NAME, "California"),
                x509.NameAttribute(NameOID.LOCALITY_NAME, "San Francisco"),
                x509.NameAttribute(NameOID.ORGANIZATION_NAME, "My Company"),
                x509.NameAttribute(NameOID.COMMON_NAME, "localhost"),
            ])
            
            cert = x509.CertificateBuilder().subject_name(
                subject
            ).issuer_name(
                issuer
            ).public_key(
                key.public_key()
            ).serial_number(
                x509.random_serial_number()
            ).not_valid_before(
                datetime.datetime.utcnow()
            ).not_valid_after(
                datetime.datetime.utcnow() + datetime.timedelta(days=365)
            ).add_extension(
                x509.SubjectAlternativeName([x509.DNSName("localhost")]),
                critical=False,
            ).sign(key, hashes.SHA256())
            
            # Save files
            os.makedirs("certs", exist_ok=True)
            key_path = os.path.join("certs", "key.pem")
            cert_path = os.path.join("certs", "cert.pem")
            
            with open(key_path, "wb") as f:
                f.write(key.private_bytes(
                    encoding=serialization.Encoding.PEM,
                    format=serialization.PrivateFormat.TraditionalOpenSSL,
                    encryption_algorithm=serialization.NoEncryption(),
                ))
                
            with open(cert_path, "wb") as f:
                f.write(cert.public_bytes(serialization.Encoding.PEM))
            
            self.cert_file.set(cert_path)
            self.key_file.set(key_path)
            messagebox.showinfo("Success", f"Self-signed certificate generated at:\n{cert_path}")
            
        except ImportError:
            if messagebox.askyesno("Dependencies Required", 
                                 "The 'cryptography' package is required to generate certificates.\n"
                                 "Would you like to install it now?"):
                import subprocess
                import sys
                subprocess.check_call([sys.executable, "-m", "pip", "install", "cryptography"])
                # Retry after installation
                self.generate_self_signed_cert()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to generate certificate: {str(e)}")
    
    def start_server(self):
        try:
            host = self.host_var.get()
            port = int(self.port_var.get())
            directory = self.directory_var.get()
            use_https = self.use_https.get()
            
            if not os.path.isdir(directory):
                messagebox.showerror("Error", f"Directory not found: {directory}")
                return
                
            if use_https:
                # Create certs directory if it doesn't exist
                os.makedirs("certs", exist_ok=True)
                cert_path = os.path.join("certs", "cert.pem")
                key_path = os.path.join("certs", "key.pem")
                
                # Check if cert and key exist, generate if not
                if not os.path.exists(cert_path) or not os.path.exists(key_path):
                    log_queue.put("Generating self-signed certificate...\n")
                    self.generate_self_signed_cert()
                    if not os.path.exists(cert_path):  # If generation failed
                        log_queue.put("Failed to generate certificate, falling back to HTTP\n")
                        self.use_https.set(False)
                else:
                    self.cert_file.set(cert_path)
                    self.key_file.set(key_path)
                    log_queue.put("Using existing certificate\n")
            
            self.server_thread = HTTPServerThread(
                host, port, directory, 
                use_https=use_https,
                cert_file=self.cert_file.get() if use_https else None,
                key_file=self.key_file.get() if use_https else None
            )
            self.server_thread.start()
            
            self.is_running = True
            self.start_button.config(text="Stop Server")
            protocol = "https" if use_https else "http"
            self.status_var.set(f"Server running at {protocol}://{host}:{port}")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to start server: {str(e)}")
            
    def stop_server(self):
        if self.server_thread and self.is_running:
            self.server_thread.stop()
            self.server_thread = None
            self.is_running = False
            self.start_button.config(text="Start Server")
            self.status_var.set("Server is stopped")
            
    def open_in_browser(self):
        if self.is_running:
            protocol = "https" if self.use_https.get() else "http"
            webbrowser.open(f"{protocol}://{self.host_var.get()}:{self.port_var.get()}")
        else:
            messagebox.showinfo("Server Not Running", "Please start the server first")
            
    def clear_logs(self):
        self.log_display.config(state='normal')
        self.log_display.delete(1.0, END)
        self.log_display.config(state='disabled')
        
    def update_log_display(self):
        while not log_queue.empty():
            try:
                log = log_queue.get_nowait()
                self.log_display.config(state='normal')
                self.log_display.insert(END, log)
                self.log_display.see(END)
                self.log_display.config(state='disabled')
            except queue.Empty:
                break
                
        self.root.after(100, self.update_log_display)

# Global queue for logging
log_queue = queue.Queue()

def main():
    root = Tk()
    app = HTTPServerGUI(root)
    root.protocol("WM_DELETE_WINDOW", lambda: on_closing(root, app))
    root.mainloop()

def on_closing(root, app):
    if app.is_running:
        app.stop_server()
    root.destroy()

if __name__ == "__main__":
    main()