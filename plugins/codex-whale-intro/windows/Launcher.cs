using System;
using System.Diagnostics;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Media.Animation;
using System.Windows.Threading;

internal static class Launcher
{
    private const string CodexPackageFamily = "OpenAI.Codex_2p2nqsd0c76g0";
    private const string CodexAppId = CodexPackageFamily + "!App";
    private const string WatcherName = @"Local\CodexWhaleIntroWatcher";
    private const string WatcherStopName = @"Local\CodexWhaleIntroWatcherStop";
    private const uint QueryLimitedInformation = 0x1000;

    [DllImport("kernel32.dll", SetLastError = true)]
    private static extern IntPtr OpenProcess(uint access, bool inheritHandle, int processId);

    [DllImport("kernel32.dll", CharSet = CharSet.Unicode)]
    private static extern int GetPackageFamilyName(IntPtr process, ref uint length, StringBuilder name);

    [DllImport("kernel32.dll")]
    private static extern bool CloseHandle(IntPtr handle);

    [STAThread]
    private static int Main(string[] args)
    {
        bool preview = args.Length == 1 && args[0] == "--preview";
        if (args.Length == 1)
        {
            switch (args[0])
            {
                case "--watch":
                    return WatchNativeLaunches();
                case "--stop-watcher":
                    return StopWatcher();
                case "--check-native":
                    return IsCodexRunning() ? 0 : 1;
            }
        }

        if (args.Length != 0 && !preview)
            return 2;

        Mutex watcher;
        if (!preview && Mutex.TryOpenExisting(WatcherName, out watcher))
        {
            using (watcher)
            {
                if (!IsCodexRunning())
                {
                    OpenCodex();
                    return 0;
                }
            }
        }

        bool firstInstance;
        using (var instance = new Mutex(true, @"Local\CodexWhaleIntro", out firstInstance))
        {
            if (!firstInstance)
                return 0;

            try
            {
                var app = new Application();
                var splash = new SplashWindow();
                app.Run(splash);
                return preview && splash.PlaybackFailed ? 1 : 0;
            }
            catch (Exception error)
            {
                Trace.WriteLine(error);
                return preview ? 1 : 0;
            }
            finally
            {
                if (!preview)
                    OpenCodex();
                instance.ReleaseMutex();
            }
        }
    }

    private static int WatchNativeLaunches()
    {
        bool firstInstance;
        using (var instance = new Mutex(false, WatcherName, out firstInstance))
        {
            if (!firstInstance)
                return 0;

            using (var stop = new EventWaitHandle(false, EventResetMode.ManualReset, WatcherStopName))
            {
                bool wasRunning = IsCodexRunning();
                while (!stop.WaitOne(250))
                {
                    bool running = IsCodexRunning();
                    if (running && !wasRunning)
                        PlayFromWatcher();

                    wasRunning = running;
                }
            }
        }
        return 0;
    }

    private static int StopWatcher()
    {
        EventWaitHandle stop;
        if (EventWaitHandle.TryOpenExisting(WatcherStopName, out stop))
        {
            using (stop)
                stop.Set();
        }
        return 0;
    }

    private static bool IsCodexRunning()
    {
        bool found = false;
        foreach (Process process in Process.GetProcessesByName("ChatGPT"))
        {
            using (process)
            {
                if (!found)
                    found = BelongsToCodexPackage(process.Id);
            }
        }
        return found;
    }

    private static bool BelongsToCodexPackage(int processId)
    {
        IntPtr handle = OpenProcess(QueryLimitedInformation, false, processId);
        if (handle == IntPtr.Zero)
            return false;

        try
        {
            var family = new StringBuilder(128);
            uint length = (uint)family.Capacity;
            return GetPackageFamilyName(handle, ref length, family) == 0 &&
                string.Equals(family.ToString(), CodexPackageFamily, StringComparison.OrdinalIgnoreCase);
        }
        finally
        {
            CloseHandle(handle);
        }
    }

    private static void PlayFromWatcher()
    {
        try
        {
            using (var current = Process.GetCurrentProcess())
            using (Process.Start(new ProcessStartInfo(current.MainModule.FileName, "--preview")
            {
                UseShellExecute = false
            }))
            {
            }
        }
        catch (Exception error)
        {
            Trace.WriteLine(error);
        }
    }

    private static void OpenCodex()
    {
        try
        {
            Process.Start("explorer.exe", @"shell:AppsFolder\" + CodexAppId);
        }
        catch (Exception error)
        {
            Trace.WriteLine(error);
            MessageBox.Show("请从 Windows 开始菜单打开 ChatGPT / Codex。", "Codex 鲸鱼娘片头");
        }
    }
}

internal sealed class SplashWindow : Window
{
    private static readonly TimeSpan SkipFade = TimeSpan.FromMilliseconds(160);
    private static readonly TimeSpan MediaLoadTimeout = TimeSpan.FromSeconds(8);
    private static readonly TimeSpan PlaybackGracePeriod = TimeSpan.FromSeconds(3);
    private readonly MediaElement video;
    private readonly DispatcherTimer watchdog;
    private bool finishing;

    public bool PlaybackFailed { get; private set; }

    public SplashWindow()
    {
        Title = "Codex Saki 启动动画";
        WindowStyle = WindowStyle.None;
        ResizeMode = ResizeMode.NoResize;
        WindowStartupLocation = WindowStartupLocation.Manual;
        ShowInTaskbar = false;
        Topmost = true;
        Background = Brushes.Black;
        Left = 0;
        Top = 0;
        Width = SystemParameters.PrimaryScreenWidth;
        Height = SystemParameters.PrimaryScreenHeight;

        video = new MediaElement
        {
            Stretch = Stretch.Uniform,
            LoadedBehavior = MediaState.Manual,
            UnloadedBehavior = MediaState.Close,
            ScrubbingEnabled = true
        };
        Content = video;

        watchdog = new DispatcherTimer { Interval = MediaLoadTimeout };
        watchdog.Tick += delegate { FailPlayback(); };

        Loaded += StartVideo;
        video.MediaOpened += ResetPlaybackWatchdog;
        video.MediaEnded += delegate { Close(); };
        video.MediaFailed += delegate { FailPlayback(); };
        PreviewKeyDown += delegate(object sender, KeyEventArgs key)
        {
            if (key.Key == Key.Escape || key.Key == Key.Space || key.Key == Key.Enter)
            {
                key.Handled = true;
                Finish();
            }
        };
        PreviewMouseLeftButtonDown += delegate { Finish(); };
        Closed += delegate { watchdog.Stop(); };
    }

    private void StartVideo(object sender, RoutedEventArgs args)
    {
        string path = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "assets", "intro.mp4");
        if (!File.Exists(path))
        {
            FailPlayback();
            return;
        }

        watchdog.Start();
        video.Source = new Uri(path);
        video.Play();
    }

    private void ResetPlaybackWatchdog(object sender, RoutedEventArgs args)
    {
        watchdog.Stop();
        watchdog.Interval = video.NaturalDuration.HasTimeSpan
            ? video.NaturalDuration.TimeSpan + PlaybackGracePeriod
            : TimeSpan.FromSeconds(20);
        watchdog.Start();
    }

    private void Finish()
    {
        if (finishing)
            return;

        finishing = true;
        var fade = new DoubleAnimation(0, new Duration(SkipFade));
        fade.Completed += delegate { Close(); };
        video.BeginAnimation(OpacityProperty, fade);
        video.BeginAnimation(MediaElement.VolumeProperty,
            new DoubleAnimation(0, new Duration(SkipFade)));
    }

    private void FailPlayback()
    {
        PlaybackFailed = true;
        Close();
    }
}
