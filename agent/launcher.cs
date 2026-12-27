using System;
using System.IO;
using System.Reflection;
using System.Diagnostics;
using System.IO.Compression;
using System.Windows.Forms;
class Launcher {
 [STAThread]
 static void Main(string[] args) {
  try {
   string root = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"WishBoard", "Build_TAG");
   if (!Directory.Exists(root)) {
    string tmp=root+"-"+Guid.NewGuid().ToString("N");
    Directory.CreateDirectory(tmp);
    using(var s=Assembly.GetExecutingAssembly().GetManifestResourceStream("bundle"))
    using(var zip=new ZipArchive(s,ZipArchiveMode.Read)) zip.ExtractToDirectory(tmp);
    Directory.Move(tmp,root);
   }
   var info=new ProcessStartInfo(Path.Combine(root,"python.exe"),"-B -I -X utf8 app\\agent\\start_studio.py"+(args.Length==1&&args[0]=="--probe"?" --probe":""));
   info.UseShellExecute=false;
   info.WorkingDirectory=root;
   info.CreateNoWindow=true;
   info.EnvironmentVariables["EASYEDA_SKILL"]=Path.Combine(root,"app","easyeda-eprj3","scripts");
   var proc=Process.Start(info);
   if(proc.WaitForExit(2100)&&proc.ExitCode!=0) MessageBox.Show("无法启动，请查看用户目录 WishBoard 下的 startup.log。");
  } catch(Exception e){MessageBox.Show(e.Message,"许愿台");}
 }
}
