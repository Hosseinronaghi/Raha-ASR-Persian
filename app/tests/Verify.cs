using System;
using System.IO;
using System.Reflection;
using System.Linq;
class Verify {
 static int Main(string[] args){
  var app=Assembly.LoadFile(Path.GetFullPath(args[0]));
  string[] names=app.GetManifestResourceNames();
  foreach(var path in Directory.GetFiles("ui","*",SearchOption.AllDirectories)){
   using(var stream=app.GetManifestResourceStream("payload/"+path.Replace('\\','/'))){
    using(var copy=new MemoryStream()){
     if(stream==null)throw new Exception("Missing "+path);
     stream.CopyTo(copy);
     if(!File.ReadAllBytes(path).SequenceEqual(copy.ToArray()))throw new Exception(path);
    }
   }
  }
  foreach(var name in new[]{"RahaVoice.exe","WebView2Loader.dll","Microsoft.Web.WebView2.Core.dll","Microsoft.Web.WebView2.WinForms.dll"}){
   if(!names.Contains("payload/"+name))throw new Exception("Missing "+name);
  }
  Console.WriteLine("Verified "+names.Length+" embedded files and assemblies.");return 0;
 }
}
