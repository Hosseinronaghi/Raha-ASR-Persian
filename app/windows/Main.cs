using System;
using System.IO;
using System.Runtime.InteropServices;
using System.Windows.Forms;
using System.Drawing;
using Microsoft.Web.WebView2.WinForms;
using Microsoft.Web.WebView2.Core;
[assembly:System.Reflection.AssemblyVersion("0.4.0.0")]
sealed class Voice : Form {
    [DllImport("user32.dll")] static extern bool RegisterHotKey(IntPtr hwnd,int id,uint mod,uint key);
    [DllImport("user32.dll")] static extern bool UnregisterHotKey(IntPtr hwnd,int id);
    [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] static extern bool SetForegroundWindow(IntPtr w);
    [DllImport("user32.dll")] static extern bool SetProcessDPIAware();
    [DllImport("user32.dll")] static extern bool IsWindow(IntPtr w);
    [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr w,out uint pid);
    readonly WebView2 web = new WebView2();
    const string Origin="https://voice.raha.invalid/";
    IntPtr target; uint targetProcess;bool registered, dictating;
    public Voice(){
        Text="Raha Voice  •  رها ویس"; Icon=Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        MinimumSize=new Size(475,550); Size=new Size(1040,900);
        StartPosition=FormStartPosition.CenterScreen;
        web.Dock=DockStyle.Fill;Controls.Add(web);Shown+=Start;
        FormClosed+=(s,e)=>{if(registered)UnregisterHotKey(Handle,1);};
    }
    async void Start(object sender,EventArgs e){
        try{
            string profile=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"RahaVoice","Profile");
            var env=await CoreWebView2Environment.CreateAsync(null,profile);
            await web.EnsureCoreWebView2Async(env);
            var w=web.CoreWebView2;
            w.SetVirtualHostNameToFolderMapping("voice.raha.invalid",Path.Combine(Application.StartupPath,"ui"),CoreWebView2HostResourceAccessKind.DenyCors);
            w.Settings.AreDevToolsEnabled=false; w.Settings.AreDefaultContextMenusEnabled=false;
            w.Settings.AreHostObjectsAllowed=false;
            w.NavigationStarting+=(s,a)=>{a.Cancel=a.Uri!=Origin+"index.html";};
            w.NewWindowRequested+=(s,a)=>{a.Handled=true;};
            w.PermissionRequested+=(s,a)=>{
               if(!a.Uri.StartsWith(Origin,StringComparison.OrdinalIgnoreCase)||a.PermissionKind!=CoreWebView2PermissionKind.Microphone)
                  a.State=CoreWebView2PermissionState.Deny;
            };
            w.DownloadStarting+=(s,a)=>{
                a.Handled=true;
                using(var dlg=new SaveFileDialog()){
                    dlg.FileName=Path.GetFileName(a.ResultFilePath);
                    if(dlg.ShowDialog(this)==DialogResult.OK)a.ResultFilePath=dlg.FileName;
                    else a.Cancel=true;
                }
            };
            w.WebMessageReceived+=(s,a)=>{
                if(a.Source!=Origin+"index.html")return;
                string txt=a.TryGetWebMessageAsString();
                if(!dictating)return;
                if(txt=="reset"){dictating=false;target=IntPtr.Zero;return;}
                if(txt.StartsWith("insert:")&&txt.Length>7)Insert(txt.Substring(7));
            };
            w.NavigationCompleted+=(s,a)=>{
                if(!registered&&a.IsSuccess){
                    registered=RegisterHotKey(Handle,1,0x4003,0x20);
                    if(!registered)Text+="  •  Hotkey unavailable";
                }
            };
            w.Navigate(Origin+"index.html");
        }catch(Exception ex){
            MessageBox.Show("Microsoft Edge WebView2 Runtime is required.\n"+ex.Message,"Raha Voice");Close();
        }
    }
    async void Insert(string text){
        dictating=false; IntPtr dest=target;target=IntPtr.Zero;
        uint pid;GetWindowThreadProcessId(dest,out pid);
        if(dest==IntPtr.Zero||!IsWindow(dest)||pid!=targetProcess)return;
        try{
            if(!SetForegroundWindow(dest))throw new Exception();
            await System.Threading.Tasks.Task.Delay(220);
            if(GetForegroundWindow()!=dest)throw new Exception();
            Clipboard.SetText(text,TextDataFormat.UnicodeText);
            if(GetForegroundWindow()==dest)SendKeys.SendWait("^v");
        }catch{MessageBox.Show("Could not paste. Copy the transcript manually.\nدرج ممکن نشد. متن را کپی کنید.");}
    }
    protected override void WndProc(ref Message m){
        if(m.Msg==0x312&&m.WParam.ToInt32()==1&&web.CoreWebView2!=null){
            IntPtr w=GetForegroundWindow();
            if(dictating){web.CoreWebView2.PostWebMessageAsString("stop");return;}
            if(w==Handle||w==IntPtr.Zero)return;
            target=w;GetWindowThreadProcessId(w,out targetProcess);dictating=true;
            if(WindowState==FormWindowState.Minimized)WindowState=FormWindowState.Normal;
            Activate();web.CoreWebView2.PostWebMessageAsString("hotkey");
        }
        base.WndProc(ref m);
    }
    [STAThread] static void Main(){
        SetProcessDPIAware(); Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        Application.Run(new Voice());
    }
}
