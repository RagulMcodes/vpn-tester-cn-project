#!/usr/bin/env python3
"""
SIMPLE VPN PROTOCOL TESTER - MANUAL CONNECTION
User-friendly flow with manual VPN connections
"""

import subprocess
import time
import json
import requests
from datetime import datetime
import platform
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd
from typing import Dict, Optional

class SimpleVPNTester:
    def __init__(self):
        self.results = []
        self.baseline = None
        
        # Available protocols to test
        self.protocols = [
            ("ProtonVPN", "OpenVPN UDP"),
            ("ProtonVPN", "OpenVPN TCP"),
            ("ProtonVPN", "WireGuard"),
            ("Wire.me", "WireGuard"),
        ]
    
    # ==================== TEST FUNCTIONS ====================
    
    def get_ip(self) -> Optional[str]:
        """Get public IP"""
        try:
            r = requests.get('https://api.ipify.org?format=json', timeout=10)
            return r.json()['ip']
        except:
            try:
                r = requests.get('https://ifconfig.me/ip', timeout=10)
                return r.text.strip()
            except:
                return None
    
    def get_location(self) -> Dict:
        """Get location info"""
        # Try multiple geolocation services
        services = [
            'https://ipapi.co/json/',
            'http://ip-api.com/json/',
            'https://ipinfo.io/json'
        ]
        
        for service in services:
            try:
                r = requests.get(service, timeout=10)
                if r.status_code != 200:
                    continue
                    
                data = r.json()
                
                # Handle different API response formats
                if 'country_name' in data:  # ipapi.co
                    return {
                        'country': data.get('country_name', 'Unknown'),
                        'city': data.get('city', 'Unknown'),
                        'isp': data.get('org', 'Unknown')
                    }
                elif 'country' in data and 'city' in data:  # ip-api.com
                    return {
                        'country': data.get('country', 'Unknown'),
                        'city': data.get('city', 'Unknown'),
                        'isp': data.get('isp', 'Unknown')
                    }
                elif 'country' in data:  # ipinfo.io
                    return {
                        'country': data.get('country', 'Unknown'),
                        'city': data.get('city', 'Unknown'),
                        'isp': data.get('org', 'Unknown')
                    }
            except:
                continue
        
        return {'country': 'Unknown', 'city': 'Unknown', 'isp': 'Unknown'}
    
    def test_speed(self) -> Optional[float]:
        """Test download speed"""
        # Updated URLs with better reliability
        test_urls = [
            ("http://speedtest.tele2.net/10MB.zip", 10),
            ("http://ipv4.download.thinkbroadband.com/10MB.zip", 10),
            ("http://speedtest.ftp.otenet.gr/files/test10Mb.db", 10),
            ("https://proof.ovh.net/files/10Mb.dat", 10),
        ]
        
        for url, expected_size in test_urls:
            try:
                print(f"    Downloading {expected_size}MB test file...")
                start = time.time()
                
                r = requests.get(url, timeout=60, stream=True)
                if r.status_code != 200:
                    print(f"    ⚠ Server returned {r.status_code}, trying next...")
                    continue
                
                total = 0
                for chunk in r.iter_content(8192):
                    if chunk:
                        total += len(chunk)
                
                duration = time.time() - start
                
                if duration > 0 and total > 0:
                    speed_mbps = (total / (1024*1024) * 8) / duration
                    print(f"    ✓ Downloaded {total/(1024*1024):.2f}MB in {duration:.2f}s")
                    return round(speed_mbps, 2)
                else:
                    print(f"    ⚠ Invalid test result, trying next...")
                    continue
                    
            except requests.exceptions.Timeout:
                print(f"    ⚠ Timeout, trying next...")
                continue
            except Exception as e:
                print(f"    ⚠ Error: {repr(e)}, trying next...")
                continue
        
        print("    ❌ All download tests failed")
        return None
    
    def test_latency(self) -> Optional[float]:
        """Test ping latency - cross-platform"""
        system = platform.system().lower()
        
        try:
            if system == 'windows':
                # Windows ping command
                r = subprocess.run(['ping', '-n', '10', '8.8.8.8'],
                                  capture_output=True, text=True, timeout=15)
                output = r.stdout
                
                # Parse Windows ping output
                for line in output.split('\n'):
                    if 'Average' in line or 'average' in line:
                        # Format: "Average = 45ms"
                        parts = line.split('=')
                        if len(parts) >= 2:
                            avg_str = parts[-1].strip().replace('ms', '').strip()
                            return float(avg_str)
            else:
                # Unix/Linux/Mac ping command
                r = subprocess.run(['ping', '-c', '10', '8.8.8.8'],
                                  capture_output=True, text=True, timeout=15)
                output = r.stdout
                
                # Parse Unix ping output
                for line in output.split('\n'):
                    if 'avg' in line or 'rtt' in line:
                        # Format: "min/avg/max/stddev = 43.1/45.2/48.3/1.2 ms"
                        parts = line.split('=')
                        if len(parts) >= 2:
                            times = parts[-1].split('/')
                            if len(times) >= 2:
                                return float(times[1].strip().split()[0])
        except Exception as e:
            print(f"    ⚠ Latency test error: {repr(e)}")
            pass
        
        return None
    
    def test_dns_leak(self) -> Dict:
        """Check DNS leak"""
        try:
            r = requests.get('https://www.dnsleaktest.com/api/v1/test', timeout=15)
            
            # Check if response is valid JSON
            if r.status_code != 200:
                return {'dns_count': 0, 'dns_servers': [], 'leak_detected': None}
            
            try:
                dns_data = r.json()
                
                # Handle if response is a list
                if isinstance(dns_data, list):
                    return {
                        'dns_count': len(dns_data),
                        'dns_servers': [s.get('ip', 'Unknown') for s in dns_data[:2]],
                        'leak_detected': len(dns_data) > 0
                    }
                # Handle if response is a dict with 'servers' key
                elif isinstance(dns_data, dict) and 'servers' in dns_data:
                    servers = dns_data['servers']
                    return {
                        'dns_count': len(servers),
                        'dns_servers': [s.get('ip', 'Unknown') for s in servers[:2]],
                        'leak_detected': len(servers) > 0
                    }
                else:
                    return {'dns_count': 0, 'dns_servers': [], 'leak_detected': None}
                    
            except json.JSONDecodeError:
                # DNS leak API might be down, skip this test
                return {'dns_count': 0, 'dns_servers': [], 'leak_detected': None}
                
        except Exception as e:
            return {'dns_count': 0, 'dns_servers': [], 'leak_detected': None}
    
    # ==================== RUN TEST ====================
    
    def run_test(self, vpn_name: str, protocol: str, is_baseline: bool = False) -> Dict:
        """Run complete test suite"""
        print(f"\n{'='*70}")
        print(f"  🔍 TESTING: {vpn_name} - {protocol}")
        print(f"{'='*70}\n")
        
        result = {
            'vpn': vpn_name,
            'protocol': protocol,
            'is_baseline': is_baseline,
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        
        # Get IP and location
        print("  [1/4] Getting IP address...")
        result['ip'] = self.get_ip()
        print(f"        ✓ IP: {result['ip']}")
        
        print("  [2/4] Getting location...")
        loc = self.get_location()
        result['location'] = loc
        if loc and loc.get('city') != 'Unknown':
            print(f"        ✓ Location: {loc.get('city')}, {loc.get('country')}")
            print(f"        ✓ ISP: {loc.get('isp')}")
        else:
            print(f"        ⚠ Location: Could not determine")
            print(f"        ⚠ ISP: Could not determine")
        
        # Security test
        if self.baseline and not is_baseline:
            print("  [3/4] Checking IP protection...")
            ip_protected = result['ip'] != self.baseline['ip']
            result['ip_protected'] = ip_protected
            status = "✅ PROTECTED" if ip_protected else "❌ LEAKED"
            print(f"        {status}")
            
            print("        Checking DNS leak...")
            dns = self.test_dns_leak()
            result['dns_leak'] = dns
            dns_status = "✅ PROTECTED" if not dns['leak_detected'] else "⚠️  POSSIBLE LEAK"
            print(f"        {dns_status} ({dns['dns_count']} DNS servers)")
        else:
            print("  [3/4] Baseline - skipping security checks...")
        
        # Speed tests
        print("  [4/4] Testing speed and latency...")
        
        # Test latency first (faster)
        result['latency_ms'] = self.test_latency()
        if result['latency_ms']:
            print(f"        ✓ Latency: {result['latency_ms']:.1f} ms")
        else:
            print(f"        ⚠ Latency: Could not measure")
        
        # Test download speed
        result['download_mbps'] = self.test_speed()
        if result['download_mbps']:
            print(f"        ✓ Download: {result['download_mbps']} Mbps")
        else:
            print(f"        ⚠ Download: Could not measure")
        
        # Calculate scores
        if self.baseline and not is_baseline:
            result['security_score'] = 100 if result.get('ip_protected') else 50
            
            baseline_speed = self.baseline.get('download_mbps')
            current_speed = result.get('download_mbps')
            
            if baseline_speed and baseline_speed > 0 and current_speed and current_speed > 0:
                speed_ratio = (current_speed / baseline_speed * 100)
                result['speed_score'] = round(min(100, speed_ratio), 1)
            else:
                # If we can't measure speed, use latency as backup indicator
                baseline_latency = self.baseline.get('latency_ms')
                current_latency = result.get('latency_ms')
                
                if baseline_latency and current_latency:
                    # Lower latency is better, so inverse the ratio
                    latency_score = (baseline_latency / current_latency * 100)
                    result['speed_score'] = round(min(100, latency_score), 1)
                else:
                    result['speed_score'] = 50  # Unknown
            
            overall = (result['security_score'] + result['speed_score']) / 2
            result['overall_score'] = round(overall, 1)
            
            print(f"\n  📊 SCORES:")
            print(f"     Security: {result['security_score']}/100")
            print(f"     Speed: {result['speed_score']}/100")
            print(f"     Overall: {result['overall_score']}/100")
        
        return result
    
    # ==================== INTERACTIVE FLOW ====================
    
    def run_baseline_test(self):
        """Step 1: Baseline test"""
        print("\n" + "🔵"*35)
        print("  STEP 1: BASELINE TEST (No VPN)")
        print("🔵"*35)
        print("\n⚠️  Please make sure ALL VPNs are DISCONNECTED")
        print("   This establishes your normal connection speed\n")
        
        input("Press ENTER when ready to test baseline... ")
        
        print("\n🔄 Running baseline test...")
        self.baseline = self.run_test("Baseline", "None", is_baseline=True)
        self.results.append(self.baseline)
        
        print("\n✅ Baseline test complete!")
        if self.baseline.get('download_mbps'):
            print(f"   Your normal speed: {self.baseline.get('download_mbps')} Mbps")
        if self.baseline.get('latency_ms'):
            print(f"   Your latency: {self.baseline.get('latency_ms'):.1f} ms")
        print(f"   Your IP: {self.baseline.get('ip')}")
        
        input("\nPress ENTER to continue to VPN testing... ")
    
    def test_vpn_protocol(self, vpn_name: str, protocol: str):
        """Test a single VPN protocol"""
        print("\n" + "🟢"*35)
        print(f"  TESTING: {vpn_name} - {protocol}")
        print("🟢"*35)
        print(f"\n📱 Please connect to {vpn_name}")
        print(f"   Protocol: {protocol}")
        print("\n   Steps:")
        print(f"   1. Open {vpn_name} app")
        print(f"   2. Select protocol: {protocol}")
        print("   3. Connect to any server")
        print("   4. Wait until connected")
        
        input("\nPress ENTER when VPN is connected... ")
        
        print("\n🔄 Running tests...")
        time.sleep(2)  # Give connection time to stabilize
        
        result = self.run_test(vpn_name, protocol)
        self.results.append(result)
        
        print("\n✅ Test complete!")
    
    def ask_continue(self) -> bool:
        """Ask if user wants to test more protocols"""
        print("\n" + "-"*70)
        response = input("Do you want to test another protocol? (yes/no): ").strip().lower()
        return response in ['yes', 'y', 'ye']
    
    def select_protocol(self) -> Optional[tuple]:
        """Let user select which protocol to test"""
        print("\n" + "="*70)
        print("  AVAILABLE PROTOCOLS")
        print("="*70)
        
        # Show only untested protocols
        tested = [(r['vpn'], r['protocol']) for r in self.results if not r['is_baseline']]
        available = [p for p in self.protocols if p not in tested]
        
        if not available:
            print("\n✅ All protocols have been tested!")
            return None
        
        print()
        for i, (vpn, protocol) in enumerate(available, 1):
            print(f"  {i}. {vpn} - {protocol}")
        
        print(f"\n  {len(available) + 1}. Skip / Finish testing")
        
        while True:
            try:
                choice = input(f"\nSelect protocol (1-{len(available)+1}): ").strip()
                choice_num = int(choice)
                
                if choice_num == len(available) + 1:
                    return None
                
                if 1 <= choice_num <= len(available):
                    return available[choice_num - 1]
                else:
                    print(f"❌ Please enter a number between 1 and {len(available)+1}")
            except ValueError:
                print("❌ Please enter a valid number")
    
    # ==================== VISUALIZATION ====================
    
    def create_chart(self):
        """Create results chart"""
        if len(self.results) < 2:
            print("⚠️  Not enough data for chart")
            return
        
        df = pd.DataFrame(self.results)
        
        # Set font to avoid emoji rendering issues
        plt.rcParams['font.family'] = 'DejaVu Sans'
        
        fig, axes = plt.subplots(2, 2, figsize=(16, 10))
        fig.suptitle('VPN PERFORMANCE TEST RESULTS', fontsize=18, fontweight='bold')
        
        # 1. Download Speed
        ax1 = axes[0, 0]
        speed_data = df[df['download_mbps'].notna()]
        if not speed_data.empty:
            labels = ['BASELINE' if r['is_baseline'] else f"{r['vpn']}\n{r['protocol']}" 
                     for _, r in speed_data.iterrows()]
            colors = ['#2ecc71' if r['is_baseline'] else '#3498db' 
                     for _, r in speed_data.iterrows()]
            
            bars = ax1.bar(range(len(labels)), speed_data['download_mbps'], color=colors)
            ax1.set_xticks(range(len(labels)))
            ax1.set_xticklabels(labels, fontsize=9, rotation=15, ha='right')
            ax1.set_ylabel('Speed (Mbps)', fontweight='bold', fontsize=12)
            ax1.set_title('DOWNLOAD SPEED', fontweight='bold', fontsize=14)
            ax1.grid(axis='y', alpha=0.3)
            
            for bar in bars:
                h = bar.get_height()
                if h:
                    ax1.text(bar.get_x() + bar.get_width()/2, h, f'{h:.1f}',
                            ha='center', va='bottom', fontsize=10, fontweight='bold')
        
        # 2. Latency
        ax2 = axes[0, 1]
        latency_data = df[df['latency_ms'].notna()]
        if not latency_data.empty:
            labels = ['BASELINE' if r['is_baseline'] else f"{r['vpn']}\n{r['protocol']}" 
                     for _, r in latency_data.iterrows()]
            colors = ['#2ecc71' if r['is_baseline'] else '#e74c3c' 
                     for _, r in latency_data.iterrows()]
            
            bars = ax2.bar(range(len(labels)), latency_data['latency_ms'], color=colors)
            ax2.set_xticks(range(len(labels)))
            ax2.set_xticklabels(labels, fontsize=9, rotation=15, ha='right')
            ax2.set_ylabel('Latency (ms)', fontweight='bold', fontsize=12)
            ax2.set_title('LATENCY (Lower = Better)', fontweight='bold', fontsize=14)
            ax2.grid(axis='y', alpha=0.3)
            
            for bar in bars:
                h = bar.get_height()
                if h:
                    ax2.text(bar.get_x() + bar.get_width()/2, h, f'{h:.0f}',
                            ha='center', va='bottom', fontsize=10, fontweight='bold')
        
        # 3. Overall Scores
        ax3 = axes[1, 0]
        vpn_data = df[~df['is_baseline']]
        if not vpn_data.empty and 'security_score' in vpn_data.columns:
            labels = [f"{r['vpn']}\n{r['protocol']}" for _, r in vpn_data.iterrows()]
            
            x = range(len(labels))
            width = 0.35
            
            ax3.bar([i - width/2 for i in x], vpn_data['security_score'], 
                   width, label='Security', color='#3498db')
            ax3.bar([i + width/2 for i in x], vpn_data['speed_score'], 
                   width, label='Speed', color='#e74c3c')
            
            ax3.set_xticks(x)
            ax3.set_xticklabels(labels, fontsize=9, rotation=15, ha='right')
            ax3.set_ylabel('Score', fontweight='bold', fontsize=12)
            ax3.set_title('PERFORMANCE SCORES', fontweight='bold', fontsize=14)
            ax3.legend(fontsize=11)
            ax3.grid(axis='y', alpha=0.3)
            ax3.set_ylim(0, 110)
        
        # 4. Summary Table
        ax4 = axes[1, 1]
        ax4.axis('off')
        
        table_data = []
        for _, r in df.iterrows():
            name = 'BASELINE' if r['is_baseline'] else f"{r['vpn']}\n{r['protocol']}"
            speed = f"{r['download_mbps']:.1f}" if r['download_mbps'] else "N/A"
            latency = f"{r['latency_ms']:.0f}" if r['latency_ms'] else "N/A"
            country = r['location'].get('country', 'N/A')
            table_data.append([name, speed, latency, country])
        
        table = ax4.table(
            cellText=table_data,
            colLabels=['Configuration', 'Speed\n(Mbps)', 'Latency\n(ms)', 'Country'],
            cellLoc='center',
            loc='center',
            colWidths=[0.3, 0.2, 0.2, 0.3]
        )
        table.auto_set_font_size(False)
        table.set_fontsize(10)
        table.scale(1, 2.5)
        
        for i in range(4):
            table[(0, i)].set_facecolor('#34495e')
            table[(0, i)].set_text_props(weight='bold', color='white')
        
        for i in range(1, len(table_data) + 1):
            for j in range(4):
                if i % 2 == 0:
                    table[(i, j)].set_facecolor('#ecf0f1')
        
        plt.tight_layout()
        plt.savefig('vpn_test_results.png', dpi=300, bbox_inches='tight')
        print("✅ Chart saved: vpn_test_results.png")
    
    def print_summary(self):
        """Print final summary"""
        print("\n" + "="*70)
        print("  📊 FINAL SUMMARY")
        print("="*70)
        
        if self.baseline:
            print(f"\n🔵 BASELINE (No VPN)")
            if self.baseline.get('download_mbps'):
                print(f"   Speed: {self.baseline.get('download_mbps')} Mbps")
            if self.baseline.get('latency_ms'):
                print(f"   Latency: {self.baseline.get('latency_ms'):.1f} ms")
            print(f"   IP: {self.baseline.get('ip')}")
        
        for r in self.results:
            if not r['is_baseline']:
                print(f"\n🟢 {r['vpn']} - {r['protocol']}")
                if r.get('download_mbps'):
                    print(f"   Speed: {r['download_mbps']} Mbps ({r.get('speed_score', 'N/A')}% of baseline)")
                if r.get('latency_ms'):
                    print(f"   Latency: {r['latency_ms']:.1f} ms")
                print(f"   Location: {r['location'].get('city')}, {r['location'].get('country')}")
                if 'security_score' in r:
                    print(f"   Security: {r['security_score']}/100")
                    print(f"   Overall: {r['overall_score']}/100")
        
        # Find best protocol
        vpn_results = [r for r in self.results if not r['is_baseline'] and 'overall_score' in r]
        if vpn_results:
            best = max(vpn_results, key=lambda x: x.get('overall_score', 0))
            print(f"\n🏆 BEST PROTOCOL: {best['vpn']} - {best['protocol']}")
            print(f"   Overall Score: {best['overall_score']}/100")
        
        print("\n" + "="*70)
    
    def save_json(self):
        """Save results to JSON"""
        with open('vpn_test_results.json', 'w') as f:
            json.dump({
                'test_date': datetime.now().isoformat(),
                'baseline': self.baseline,
                'results': self.results
            }, f, indent=2)
        print("✅ Data saved: vpn_test_results.json")

# ==================== MAIN FLOW ====================

def main():
    print("="*70)
    print("  🚀 VPN PROTOCOL TESTER")
    print("  Simple, manual, step-by-step testing")
    print("="*70)
    print("\nThis tool will help you test:")
    print("  ✓ Download speed")
    print("  ✓ Network latency")
    print("  ✓ IP protection")
    print("  ✓ DNS leak detection")
    print("\nYou'll manually connect to each VPN as prompted.")
    
    input("\nPress ENTER to start... ")
    
    tester = SimpleVPNTester()
    
    # Step 1: Baseline
    tester.run_baseline_test()
    
    # Step 2: Test VPN protocols
    while True:
        selected = tester.select_protocol()
        
        if selected is None:
            print("\n✅ Finishing testing...")
            break
        
        vpn_name, protocol = selected
        tester.test_vpn_protocol(vpn_name, protocol)
        
        if not tester.ask_continue():
            break
    
    # Step 3: Generate reports
    print("\n" + "="*70)
    print("  GENERATING REPORTS...")
    print("="*70 + "\n")
    
    tester.print_summary()
    tester.create_chart()
    tester.save_json()
    
    print("\n" + "="*70)
    print("  ✅ TESTING COMPLETE!")
    print("="*70)
    print("\n📁 Files created:")
    print("   • vpn_test_results.png (Visual chart)")
    print("   • vpn_test_results.json (Raw data)")
    print("\n💡 View chart:")
    print("   start vpn_test_results.png (Windows)")
    print("   or: xdg-open vpn_test_results.png (Linux)")
    print("\n" + "="*70)

if __name__ == "__main__":
    main()