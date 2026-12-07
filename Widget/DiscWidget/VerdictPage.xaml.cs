using System;
using System.IO;
using Microsoft.Gaming.XboxGameBar;
using Windows.Data.Json;
using Windows.Storage;
using Windows.UI;
using Windows.UI.Xaml;
using Windows.UI.Xaml.Controls;
using Windows.UI.Xaml.Media;
using Windows.UI.Xaml.Navigation;

namespace DiscWidget
{
    public sealed partial class VerdictPage : Page
    {
        private XboxGameBarWidget widget;
        private readonly DispatcherTimer timer = new DispatcherTimer { Interval = TimeSpan.FromMilliseconds(100) };
        private string currentVerdict, currentIdentity, currentDetail;
        private const long TimeoutMs = 1000;
        private double lastValidTimestamp;
        private const string StateFileName = "widget-state-v1.json";
        private long nextStateWrite;
        private const string FileName = "disc-verdict-v1.json";
        public VerdictPage()
        {
            InitializeComponent();
            timer.Tick += (s, e) => { PublishState(); ReadMailbox(); };
            Loaded += (s, e) => { Clear(); nextStateWrite = 0; PublishState(); ReadMailbox(); timer.Start(); };
            Unloaded += (s, e) => { timer.Stop(); Clear(); RemoveState(); };
        }
        protected override void OnNavigatedTo(NavigationEventArgs e)
        {
            base.OnNavigatedTo(e);
            widget = e.Parameter as XboxGameBarWidget;
            Clear();
        }
        protected override void OnNavigatedFrom(NavigationEventArgs e)
        {
            timer.Stop(); Clear(); RemoveState(); widget = null;
            base.OnNavigatedFrom(e);
        }
        // A separate local heartbeat reports only the Game Bar settings, never disc data.
        private void PublishState()
        {
            if (widget == null) return;
            long now = DateTimeOffset.UtcNow.ToUnixTimeMilliseconds();
            if (now < nextStateWrite && now >= nextStateWrite - 1000) return;
            nextStateWrite = now + 1000;
            try
            {
                var state = new JsonObject();
                state["version"] = JsonValue.CreateNumberValue(1);
                state["timestamp_ms"] = JsonValue.CreateNumberValue(now);
                state["click_through"] = JsonValue.CreateBooleanValue(widget.ClickThroughEnabled);
                state["pinned"] = JsonValue.CreateBooleanValue(widget.Pinned);
                string path = Path.Combine(ApplicationData.Current.LocalFolder.Path, StateFileName);
                // A concurrent partial read is treated as unknown by Suite, never ready.
                byte[] bytes = System.Text.Encoding.UTF8.GetBytes(state.Stringify());
                using (var stream = new FileStream(path, FileMode.Create, FileAccess.Write, FileShare.ReadWrite | FileShare.Delete))
                    stream.Write(bytes, 0, bytes.Length);
            }
            catch (Exception) { } // Reporting must not interrupt verdict rendering.
        }
        private void RemoveState()
        {
            if (widget == null) return;
            try { File.Delete(Path.Combine(ApplicationData.Current.LocalFolder.Path, StateFileName)); }
            catch (Exception) { } // Expiry handles abrupt closure or a busy file.
        }
        private void Clear(string reason = "Lifecycle")
        {
            if (currentVerdict != null)
            {
                // Record only actual hide transitions, for diagnosing flicker.
                try
                {
                    string path = Path.Combine(ApplicationData.Current.LocalFolder.Path, "widget-hide.log");
                    if (File.Exists(path) && new FileInfo(path).Length > 65536) File.Delete(path);
                    File.AppendAllText(path, DateTimeOffset.UtcNow.ToString("o") + " " + reason + Environment.NewLine);
                }
                catch (Exception) { }
            }
            VerdictPanel.Visibility = Visibility.Collapsed;
            Verdict.Text = Identity.Text = Status.Text = string.Empty;
            currentVerdict = currentIdentity = currentDetail = null;
            lastValidTimestamp = 0;
        }
        private void HandleReadFailure()
        {
            // Atomic file replacement can transiently race an open. Do not
            // repaint an unchanged verdict on one failed read. Its original
            // expiry still applies; an explicit hidden record clears at once.
            double age = DateTimeOffset.UtcNow.ToUnixTimeMilliseconds() - lastValidTimestamp;
            if (lastValidTimestamp == 0 || age > TimeoutMs || age < -250)
                Clear("Mailbox unavailable / expired");
        }
        private static bool TryColor(string verdict, out Color color)
        {
            switch (verdict)
            {
                case "GOD": color = Color.FromArgb(255,212,154,255); return true;
                case "GREAT": color = Color.FromArgb(255,185,232,109); return true;
                case "GOOD": color = Color.FromArgb(255,142,185,250); return true;
                case "DISCARD": color = Color.FromArgb(255,255,154,154); return true;
                case "MISMATCH": color = Color.FromArgb(255,255,179,92); return true;
                case "UNCLASSIFIED": case "NO MATCH": case "UNREADABLE": case "AMBIGUOUS":
                    color = Color.FromArgb(255,161,170,184); return true;
                default: color = Colors.Transparent; return false;
            }
        }
        private void ReadMailbox()
        {
            try
            {
                // The only data source is this widget's own LocalState directory.
                // Share delete so the desktop writer can atomically replace the file.
                string path = Path.Combine(ApplicationData.Current.LocalFolder.Path, FileName);
                string text;
                using (var stream = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete))
                {
                    if (stream.Length > 16384) { Clear("Oversized record"); return; }
                    using (var reader = new StreamReader(stream)) text = reader.ReadToEnd();
                }
                JsonObject record;
                if (!JsonObject.TryParse(text, out record) || record.GetNamedNumber("version", 0) != 1) { Clear("Invalid record"); return; }
                if (!record.GetNamedBoolean("visible", false)) { Clear("Assistant explicitly hid verdict"); return; }
                double timestamp = record.GetNamedNumber("timestamp_ms", 0);
                double age = DateTimeOffset.UtcNow.ToUnixTimeMilliseconds() - timestamp;
                if (double.IsNaN(age) || age < -250 || age > TimeoutMs) { Clear("Expired record"); return; }
                string verdict = record.GetNamedString("verdict", "");
                Color color;
                if (!TryColor(verdict, out color)) { Clear("Invalid verdict"); return; }
                string identity = record.GetNamedString("identity", "");
                string detail = record.GetNamedString("detail", "");
                if (identity.Length > 512 || detail.Length > 1024) { Clear("Invalid text length"); return; }
                lastValidTimestamp = timestamp;
                if (currentVerdict == verdict && currentIdentity == identity && currentDetail == detail) return;
                // Update all content on one UI dispatch, without hiding an already visible panel.
                Verdict.Text = verdict; Verdict.Foreground = new SolidColorBrush(color);
                Identity.Text = identity; Status.Text = detail;
                currentVerdict = verdict; currentIdentity = identity; currentDetail = detail;
                VerdictPanel.Visibility = Visibility.Visible;
            }
            catch (IOException) { HandleReadFailure(); }
            catch (UnauthorizedAccessException) { HandleReadFailure(); }
            catch (Exception) { Clear("Invalid mailbox data"); }
        }
    }
}
