using System;
using Microsoft.Gaming.XboxGameBar;
using Windows.ApplicationModel.Activation;
using Windows.UI.Xaml;
using Windows.UI.Xaml.Controls;

namespace DiscWidget
{
    sealed partial class App : Application
    {
        public App() { InitializeComponent(); }

        protected override void OnActivated(IActivatedEventArgs args)
        {
            var protocol = args as IProtocolActivatedEventArgs;
            if (protocol == null || !string.Equals(protocol.Uri.Scheme, "ms-gamebarwidget", StringComparison.OrdinalIgnoreCase)) return;
            var activation = args as XboxGameBarWidgetActivatedEventArgs;
            if (activation == null || !activation.IsLaunchActivation || activation.AppExtensionId != "VerdictDemo") return;
            var window = Window.Current;
            var frame = new Frame();
            window.Content = frame;
            var widget = new XboxGameBarWidget(activation, window.CoreWindow, frame);
            // Page retains this instance for the lifetime of the hosted view.
            if (!frame.Navigate(typeof(VerdictPage), widget)) throw new InvalidOperationException("Widget navigation failed.");
            window.Activate();
        }

        protected override void OnLaunched(LaunchActivatedEventArgs args)
        {
            var frame = new Frame();
            Window.Current.Content = frame;
            frame.Navigate(typeof(VerdictPage));
            Window.Current.Activate();
        }
    }
}
