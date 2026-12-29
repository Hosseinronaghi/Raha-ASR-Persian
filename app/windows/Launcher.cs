using System;
using System.IO;
using System.Diagnostics;
using System.Windows.Forms;
using System.Reflection;
[assembly:AssemblyTitle("Raha Voice")]
[assembly:AssemblyVersion("0.4.0.0")]
class Launcher {
    [STAThread] static void Main() {
        string dir=Path.Combine(Path.GetTempPath(),"RahaVoice-"+Guid.NewGuid().ToString("N"));
        try{
            Directory.CreateDirectory(dir);
            Assembly exe=Assembly.GetExecutingAssembly();
            foreach(var name in exe.GetManifestResourceNames()){
                if(!name.StartsWith("payload/")||name.Contains(".."))continue;
                string destination=Path.Combine(dir,name.Substring(8));
                Directory.CreateDirectory(Path.GetDirectoryName(destination));
                using(Stream input=exe.GetManifestResourceStream(name))
                using(Stream output=File.Create(destination))input.CopyTo(output);
            }
            var info=new ProcessStartInfo(Path.Combine(dir,"RahaVoice.exe")){WorkingDirectory=dir,UseShellExecute=false};
            using(var app=Process.Start(info))app.WaitForExit();
        }catch(Exception e){MessageBox.Show(e.Message,"Raha Voice");}
        finally{try{Directory.Delete(dir,true);}catch{}}
    }
}
