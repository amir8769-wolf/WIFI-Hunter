import re
import threading
from kivy.app import App
from kivy.clock import Clock
from kivy.lang import Builder
from kivy.properties import StringProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.popup import Popup

KV = r"""
#:import dp kivy.metrics.dp

<NetworkCard>:
    orientation: "vertical"
    size_hint_y: None
    height: dp(76)
    padding: dp(12)
    spacing: dp(3)
    canvas.before:
        Color:
            rgba: .085, .15, .16, .98
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(14)]
    Label:
        text: root.ssid
        color: .48, 1, .76, 1
        bold: True
        halign: "left"
        text_size: self.size
    Label:
        text: "Security: " + root.security + "     Signal: " + root.signal
        color: .80, .87, .87, 1
        font_size: "12sp"
        halign: "left"
        text_size: self.size

<MainScreen>:
    orientation: "vertical"
    padding: dp(18)
    spacing: dp(12)
    canvas.before:
        Color:
            rgba: .025, .045, .06, 1
        Rectangle:
            pos: self.pos
            size: self.size

    BoxLayout:
        orientation: "vertical"
        size_hint_y: None
        height: dp(66)
        Label:
            text: "[b]WIFI HUNTER[/b]"
            markup: True
            font_size: "25sp"
            color: .42, 1, .72, 1
        Label:
            text: "ANDROID NETWORK SECURITY AUDITOR"
            font_size: "10sp"
            color: .55, .70, .72, 1

    BoxLayout:
        size_hint_y: None
        height: dp(62)
        padding: dp(10)
        canvas.before:
            Color:
                rgba: .08, .15, .16, .95
            RoundedRectangle:
                pos: self.pos
                size: self.size
                radius: [dp(16)]
        Label:
            text: root.status
            color: .55, 1, .75, 1
            halign: "center"
            valign: "middle"
            text_size: self.size

    Button:
        text: "SCAN NEARBY WI-FI"
        size_hint_y: None
        height: dp(50)
        background_normal: ""
        background_color: .05, .55, .35, 1
        on_release: root.scan()

    Label:
        text: "DISCOVERED NETWORKS"
        size_hint_y: None
        height: dp(24)
        color: .42, 1, .72, 1
        bold: True
        halign: "left"
        text_size: self.size

    ScrollView:
        do_scroll_x: False
        GridLayout:
            id: network_list
            cols: 1
            spacing: dp(8)
            size_hint_y: None
            height: self.minimum_height

    Label:
        text: "Educational use • Authorized networks only"
        size_hint_y: None
        height: dp(30)
        font_size: "10sp"
        color: .5, .62, .65, 1
"""

class NetworkCard(BoxLayout):
    ssid = StringProperty("")
    security = StringProperty("Unknown")
    signal = StringProperty("Unknown")

class MainScreen(BoxLayout):
    status = StringProperty("Ready — tap scan to discover nearby networks")

    def scan(self):
        try:
            from android.permissions import request_permissions, Permission
            request_permissions(
                [Permission.ACCESS_FINE_LOCATION],
                self._on_permissions
            )
        except Exception:
            self._on_permissions([], [])

    def _on_permissions(self, permissions, grants):
        if grants and not all(grants):
            self.status = "Location permission is required for Wi-Fi scan results."
            return
        self.status = "Scanning Wi-Fi…"
        threading.Thread(target=self._scan_worker, daemon=True).start()

    def _scan_worker(self):
        try:
            from jnius import autoclass
            from android import mActivity
            Context = autoclass("android.content.Context")
            WifiManager = autoclass("android.net.wifi.WifiManager")
            wifi = mActivity.getApplicationContext().getSystemService(
                Context.WIFI_SERVICE
            )
            if wifi is None:
                raise RuntimeError("Android Wi-Fi service is unavailable.")

            # Results may be cached or throttled by Android.
            wifi.startScan()
            results = wifi.getScanResults()
            rows = []
            for item in results:
                name = item.SSID or "(Hidden network)"
                caps = item.capabilities or "Unknown"
                level = f"{item.level} dBm"
                rows.append((name, caps, level))
            Clock.schedule_once(lambda dt: self._display(rows), 0)
        except Exception as exc:
            Clock.schedule_once(lambda dt, msg=str(exc): self._error(msg), 0)

    def _display(self, rows):
        self.ids.network_list.clear_widgets()
        if not rows:
            self.status = (
                "No scan results. Turn Wi-Fi and Location on, grant permission, "
                "and retry later. Android may throttle scans."
            )
            return
        for ssid, security, signal in rows:
            self.ids.network_list.add_widget(
                NetworkCard(ssid=ssid, security=security, signal=signal)
            )
        self.status = f"Found {len(rows)} network(s)"

    def _error(self, message):
        self.status = "Scan unavailable"
        Popup(
            title="Wi-Fi scan",
            content=Label(text=message),
            size_hint=(.88, .42)
        ).open()

class WiFiHunterAndroid(App):
    def build(self):
        Builder.load_string(KV)
        return MainScreen()

if __name__ == "__main__":
    WiFiHunterAndroid().run()