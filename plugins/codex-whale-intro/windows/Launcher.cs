using System;
using System.Diagnostics;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Automation;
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
    private const uint ForegroundEvent = 0x0003;
    private const uint WindowShownEvent = 0x8002;
    private const uint SkipOwnProcess = 0x0002;
    private const uint RootWindow = 2;

    private delegate void WindowEvent(IntPtr hook, uint kind, IntPtr window,
        int objectId, int childId, uint thread, uint eventTime);

    [DllImport("user32.dll", SetLastError = true)]
    private static extern IntPtr SetWinEventHook(uint first, uint last, IntPtr module,
        WindowEvent callback, uint process, uint thread, uint flags);

    [DllImport("user32.dll")]
    private static extern bool UnhookWinEvent(IntPtr hook);

    [DllImport("user32.dll")]
    private static extern IntPtr GetAncestor(IntPtr window, uint flags);

    [DllImport("user32.dll")]
    private static extern uint GetWindowThreadProcessId(IntPtr window, out uint processId);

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
        bool handoff = args.Length == 1 && args[0] == "--handoff";
        bool playbackOnly = preview || handoff;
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

        if (args.Length != 0 && !playbackOnly)
            return 2;

        Mutex watcher;
        if (!playbackOnly && Mutex.TryOpenExisting(WatcherName, out watcher))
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

        return RunPlayer(playbackOnly, handoff);
    }

    private static int RunPlayer(bool playbackOnly, bool handoff)
    {
        bool firstInstance;
        using (var instance = new Mutex(true, @"Local\CodexWhaleIntro", out firstInstance))
        {
            if (!firstInstance)
            {
                if (handoff)
                    WriteStartupLog("Playback skipped because the player was already running.");
                return 0;
            }

            try
            {
                var app = new Application();
                var splash = new SplashWindow(handoff ? (Func<bool>)IsCodexReady : null);
                if (handoff)
                    splash.ContentRendered += delegate { WriteStartupLog("Playback window shown."); };
                app.Run(splash);
                if (handoff)
                    WriteStartupLog(splash.PlaybackFailed ? "Playback failed." : "Playback window closed.");
                return playbackOnly && splash.PlaybackFailed ? 1 : 0;
            }
            catch (Exception error)
            {
                Trace.WriteLine(error);
                if (handoff)
                    WriteStartupLog("Playback error: " + error.GetType().Name);
                return playbackOnly ? 1 : 0;
            }
            finally
            {
                if (!playbackOnly)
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
                // Processes that were already alive when the watcher started are warm launches.
                DateTime latestStart = DateTime.UtcNow;
                WindowEvent onWindow = delegate(IntPtr hook, uint kind, IntPtr window,
                    int objectId, int childId, uint thread, uint eventTime)
                {
                    if (objectId == 0 && childId == 0)
                        ObserveApplicationWindow(window, ref latestStart);
                };

                IntPtr shown = SetWinEventHook(WindowShownEvent, WindowShownEvent, IntPtr.Zero,
                    onWindow, 0, 0, SkipOwnProcess);
                IntPtr foreground = SetWinEventHook(ForegroundEvent, ForegroundEvent, IntPtr.Zero,
                    onWindow, 0, 0, SkipOwnProcess);
                if (shown == IntPtr.Zero && foreground == IntPtr.Zero)
                {
                    WriteStartupLog("Could not listen for Windows events: " + Marshal.GetLastWin32Error());
                    return 1;
                }

                var dispatcher = Dispatcher.CurrentDispatcher;
                var stopRequest = ThreadPool.RegisterWaitForSingleObject(stop, delegate
                {
                    dispatcher.BeginInvokeShutdown(DispatcherPriority.Send);
                }, null, Timeout.Infinite, true);

                try
                {
                    WriteStartupLog("Watcher started. Listening for new Codex processes.");
                    Dispatcher.Run();
                }
                finally
                {
                    stopRequest.Unregister(null);
                    if (shown != IntPtr.Zero)
                        UnhookWinEvent(shown);
                    if (foreground != IntPtr.Zero)
                        UnhookWinEvent(foreground);
                    GC.KeepAlive(onWindow);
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

    private static void ObserveApplicationWindow(IntPtr window, ref DateTime latestStart)
    {
        if (window == IntPtr.Zero || GetAncestor(window, RootWindow) != window)
            return;

        uint processId;
        if (GetWindowThreadProcessId(window, out processId) == 0 || processId == 0)
            return;

        try
        {
            using (var process = Process.GetProcessById((int)processId))
            {
                if (!string.Equals(process.ProcessName, "ChatGPT", StringComparison.OrdinalIgnoreCase))
                    return;

                DateTime started = process.StartTime.ToUniversalTime();
                if (started <= latestStart || process.MainWindowHandle != window ||
                    !BelongsToCodexPackage(process.Id))
                    return;

                latestStart = started;
                WriteStartupLog("New Codex process opened its main window. PID: " + processId);
                PlayFromWatcher();
            }
        }
        catch (ArgumentException)
        {
            // The target process already exited.
        }
        catch (InvalidOperationException)
        {
            // The window or process changed while being inspected.
        }
        catch (System.ComponentModel.Win32Exception)
        {
            // Protected system windows are outside the watcher scope.
        }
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

    private static bool IsCodexReady()
    {
        bool found = false;
        foreach (Process process in Process.GetProcessesByName("ChatGPT"))
        {
            using (process)
            {
                if (found)
                    continue;

                try
                {
                    IntPtr handle = process.MainWindowHandle;
                    if (handle != IntPtr.Zero && BelongsToCodexPackage(process.Id))
                        found = HasInteractiveContent(handle);
                }
                catch (Exception error)
                {
                    Trace.WriteLine(error);
                }
            }
        }
        return found;
    }

    private static bool HasInteractiveContent(IntPtr handle)
    {
        var window = AutomationElement.FromHandle(handle);
        if (window == null || window.Current.IsOffscreen)
            return false;

        var chatOrSignIn = new OrCondition(
            new PropertyCondition(AutomationElement.ControlTypeProperty, ControlType.Edit),
            new AndCondition(
                new PropertyCondition(AutomationElement.ControlTypeProperty, ControlType.Button),
                new OrCondition(
                    new PropertyCondition(AutomationElement.NameProperty, "New chat", PropertyConditionFlags.IgnoreCase),
                    new PropertyCondition(AutomationElement.NameProperty, "Sign in", PropertyConditionFlags.IgnoreCase),
                    new PropertyCondition(AutomationElement.NameProperty, "Log in", PropertyConditionFlags.IgnoreCase),
                    new PropertyCondition(AutomationElement.NameProperty, "新建聊天"),
                    new PropertyCondition(AutomationElement.NameProperty, "新建对话"),
                    new PropertyCondition(AutomationElement.NameProperty, "登录"),
                    new PropertyCondition(AutomationElement.NameProperty, "切换模式，当前模式：Codex"))));
        var interactive = new AndCondition(chatOrSignIn,
            new PropertyCondition(AutomationElement.IsEnabledProperty, true),
            new PropertyCondition(AutomationElement.IsOffscreenProperty, false));
        if (window.FindFirst(TreeScope.Descendants, interactive) != null)
            return true;

        // Chromium can expose the renderer later than the window's initial accessibility tree.
        var renderer = window.FindFirst(TreeScope.Descendants,
            new PropertyCondition(AutomationElement.ClassNameProperty, "Chrome_RenderWidgetHostHWND"));
        if (renderer == null || renderer.Current.NativeWindowHandle == 0)
            return false;

        var content = AutomationElement.FromHandle(new IntPtr(renderer.Current.NativeWindowHandle));
        return content != null && content.FindFirst(TreeScope.Descendants, interactive) != null;
    }

    private static void PlayFromWatcher()
    {
        try
        {
            using (var current = Process.GetCurrentProcess())
            using (var player = Process.Start(new ProcessStartInfo(current.MainModule.FileName, "--handoff")
            {
                UseShellExecute = false
            }))
            {
                WriteStartupLog("Started player. PID: " + (player == null ? "unknown" : player.Id.ToString()));
            }
        }
        catch (Exception error)
        {
            Trace.WriteLine(error);
            WriteStartupLog("Could not start player: " + error.GetType().Name);
        }
    }

    internal static void WriteStartupLog(string message)
    {
        try
        {
            string directory = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                "CodexWhaleIntro");
            Directory.CreateDirectory(directory);
            string path = Path.Combine(directory, "startup.log");
            if (File.Exists(path) && new FileInfo(path).Length >= 65536)
                File.WriteAllText(path, string.Empty);
            File.AppendAllText(path, DateTimeOffset.Now.ToString("o") + " " + message + Environment.NewLine);
        }
        catch (IOException error)
        {
            Trace.WriteLine(error);
        }
        catch (UnauthorizedAccessException error)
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
    private static readonly TimeSpan HandoffFade = TimeSpan.FromMilliseconds(360);
    private static readonly TimeSpan MediaLoadTimeout = TimeSpan.FromSeconds(8);
    private static readonly TimeSpan PlaybackGracePeriod = TimeSpan.FromSeconds(3);
    private static readonly TimeSpan EndingReserve = TimeSpan.FromMilliseconds(480);
    private static readonly TimeSpan MaximumHandoffWait = TimeSpan.FromSeconds(10);
    private static readonly TimeSpan ReadinessPollInterval = TimeSpan.FromMilliseconds(300);
    private readonly MediaElement video;
    private readonly DispatcherTimer watchdog;
    private readonly DispatcherTimer handoffTimer;
    private readonly Func<bool> checkReady;
    private readonly Border waitNotice;
    private readonly Stopwatch elapsed = new Stopwatch();
    private Task<bool> readinessProbe;
    private TimeSpan nextProbe;
    private TimeSpan? mediaDuration;
    private TimeSpan? holdPosition;
    private TimeSpan? handoffDeadline;
    private bool dynamicHandoff;
    private bool interfaceReady;
    private bool finishing;

    public bool PlaybackFailed { get; private set; }

    public SplashWindow(Func<bool> checkReady)
    {
        this.checkReady = checkReady;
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
        var layout = new Grid();
        layout.Children.Add(video);
        waitNotice = new Border
        {
            HorizontalAlignment = HorizontalAlignment.Center,
            VerticalAlignment = VerticalAlignment.Bottom,
            Margin = new Thickness(0, 0, 0, 40),
            Padding = new Thickness(17, 7, 17, 7),
            CornerRadius = new CornerRadius(4),
            Background = new SolidColorBrush(Color.FromArgb(205, 12, 21, 33)),
            IsHitTestVisible = false,
            Visibility = Visibility.Collapsed,
            Child = new TextBlock
            {
                Text = "正在打开 Codex…",
                Foreground = Brushes.White,
                FontSize = 15
            }
        };
        layout.Children.Add(waitNotice);
        Content = layout;

        watchdog = new DispatcherTimer { Interval = MediaLoadTimeout };
        watchdog.Tick += delegate { FailPlayback(); };
        handoffTimer = new DispatcherTimer { Interval = TimeSpan.FromMilliseconds(50) };
        handoffTimer.Tick += CheckHandoff;

        Loaded += StartVideo;
        video.MediaOpened += ResetPlaybackWatchdog;
        video.MediaEnded += delegate { Close(); };
        video.MediaFailed += delegate { FailPlayback(); };
        PreviewKeyDown += delegate(object sender, KeyEventArgs key)
        {
            if (key.Key == Key.Escape || key.Key == Key.Space || key.Key == Key.Enter)
            {
                key.Handled = true;
                Finish(SkipFade);
            }
        };
        PreviewMouseLeftButtonDown += delegate { Finish(SkipFade); };
        Closed += delegate
        {
            watchdog.Stop();
            handoffTimer.Stop();
        };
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
        holdPosition = ReadHandoffPosition(path);
        dynamicHandoff = holdPosition.HasValue;
        if (checkReady != null && !dynamicHandoff)
            mediaDuration = ReadMediaDuration(path);
        video.Source = new Uri(path);
        video.Play();
        if (checkReady != null || dynamicHandoff)
        {
            elapsed.Start();
            handoffTimer.Start();
        }
    }

    private static TimeSpan? ReadHandoffPosition(string path)
    {
        string marker = Path.ChangeExtension(path, ".handoff-ms.txt");
        try
        {
            int milliseconds;
            if (File.Exists(marker) && int.TryParse(File.ReadAllText(marker), out milliseconds) && milliseconds > 0)
                return TimeSpan.FromMilliseconds(milliseconds);
        }
        catch (IOException error)
        {
            Trace.WriteLine(error);
        }
        catch (UnauthorizedAccessException error)
        {
            Trace.WriteLine(error);
        }
        return null;
    }

    private static TimeSpan? ReadMediaDuration(string path)
    {
        try
        {
            // WPF can report the duration rounded down to whole seconds for an MP4.
            dynamic shell = Activator.CreateInstance(Type.GetTypeFromProgID("Shell.Application"));
            dynamic folder = shell.NameSpace(Path.GetDirectoryName(path));
            dynamic item = folder.ParseName(Path.GetFileName(path));
            long ticks = Convert.ToInt64((object)item.ExtendedProperty("System.Media.Duration"));
            if (ticks > 0)
                return TimeSpan.FromTicks(ticks);
        }
        catch (Exception error)
        {
            Trace.WriteLine(error);
        }
        return null;
    }

    private void ResetPlaybackWatchdog(object sender, RoutedEventArgs args)
    {
        watchdog.Stop();
        watchdog.Interval = TimeSpan.FromSeconds(20);
        if (video.NaturalDuration.HasTimeSpan)
        {
            TimeSpan duration = mediaDuration ?? video.NaturalDuration.TimeSpan;
            watchdog.Interval = duration + PlaybackGracePeriod;
            if (checkReady != null && !dynamicHandoff && duration > EndingReserve)
                holdPosition = duration - EndingReserve;
        }
        watchdog.Start();
    }

    private void CheckHandoff(object sender, EventArgs args)
    {
        TimeSpan now = elapsed.Elapsed;
        if (readinessProbe != null && readinessProbe.IsCompleted)
        {
            Task<bool> completedProbe = readinessProbe;
            readinessProbe = null;
            if (completedProbe.IsFaulted)
                Trace.WriteLine(completedProbe.Exception);
            if (completedProbe.Status == TaskStatus.RanToCompletion && completedProbe.Result)
            {
                interfaceReady = true;
                Launcher.WriteStartupLog("Codex interface detected.");
                if (!dynamicHandoff || handoffDeadline.HasValue)
                {
                    ResumeEnding();
                    return;
                }
            }
        }

        if (handoffDeadline.HasValue)
        {
            if (now >= handoffDeadline.Value)
            {
                Launcher.WriteStartupLog("Codex interface wait timed out.");
                ResumeEnding();
                return;
            }
        }
        else if (holdPosition.HasValue && video.Position >= holdPosition.Value)
        {
            if (dynamicHandoff && (checkReady == null || interfaceReady))
            {
                Finish(HandoffFade);
                return;
            }
            if (dynamicHandoff)
            {
                // The rest of this video is a continuous idle section. Keep the decoder running.
                Launcher.WriteStartupLog("Playing idle motion while waiting for Codex.");
            }
            else
            {
                watchdog.Stop();
                video.Pause();
            }
            waitNotice.Visibility = Visibility.Visible;
            handoffDeadline = now + MaximumHandoffWait;
        }

        if (checkReady != null && !interfaceReady && readinessProbe == null && now >= nextProbe)
        {
            // The other app's UI Automation provider can take time to answer.
            readinessProbe = Task.Run(checkReady);
            nextProbe = now + ReadinessPollInterval;
        }
    }

    private void ResumeEnding()
    {
        if (dynamicHandoff)
        {
            Finish(HandoffFade);
            return;
        }
        handoffTimer.Stop();
        if (!handoffDeadline.HasValue)
            return;

        waitNotice.Visibility = Visibility.Collapsed;
        watchdog.Interval = PlaybackGracePeriod;
        watchdog.Start();
        video.Play();
    }

    private void Finish(TimeSpan fadeDuration)
    {
        if (finishing)
            return;

        finishing = true;
        watchdog.Stop();
        handoffTimer.Stop();
        waitNotice.Visibility = Visibility.Collapsed;
        var fade = new DoubleAnimation(0, new Duration(fadeDuration));
        fade.Completed += delegate { Close(); };
        video.BeginAnimation(OpacityProperty, fade);
        video.BeginAnimation(MediaElement.VolumeProperty,
            new DoubleAnimation(0, new Duration(fadeDuration)));
    }

    private void FailPlayback()
    {
        PlaybackFailed = true;
        Close();
    }
}
