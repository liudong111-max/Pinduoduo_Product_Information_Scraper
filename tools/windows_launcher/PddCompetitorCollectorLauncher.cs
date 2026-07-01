using System;
using System.Diagnostics;
using System.IO;
using System.Windows.Forms;

namespace PddCompetitorCollectorLauncher
{
    internal static class Program
    {
        [STAThread]
        private static void Main()
        {
            string projectRoot = AppDomain.CurrentDomain.BaseDirectory;
            string appPath = Path.Combine(projectRoot, "app.py");
            string pythonw = Path.Combine(projectRoot, ".venv", "Scripts", "pythonw.exe");
            string python = Path.Combine(projectRoot, ".venv", "Scripts", "python.exe");

            string interpreter = File.Exists(pythonw) ? pythonw : python;
            if (!File.Exists(interpreter))
            {
                MessageBox.Show(
                    "没有找到项目虚拟环境：.venv\\Scripts\\pythonw.exe\r\n\r\n请先运行 scripts\\setup_dev.ps1 安装运行环境。",
                    "启动失败",
                    MessageBoxButtons.OK,
                    MessageBoxIcon.Error);
                return;
            }

            if (!File.Exists(appPath))
            {
                MessageBox.Show(
                    "没有找到 app.py，请确认启动器放在项目根目录。",
                    "启动失败",
                    MessageBoxButtons.OK,
                    MessageBoxIcon.Error);
                return;
            }

            try
            {
                ProcessStartInfo startInfo = new ProcessStartInfo
                {
                    FileName = interpreter,
                    Arguments = "\"" + appPath + "\"",
                    WorkingDirectory = projectRoot,
                    UseShellExecute = false,
                    CreateNoWindow = true,
                    WindowStyle = ProcessWindowStyle.Hidden
                };

                Process.Start(startInfo);
            }
            catch (Exception ex)
            {
                MessageBox.Show(
                    "工具启动失败：\r\n" + ex.Message,
                    "启动失败",
                    MessageBoxButtons.OK,
                    MessageBoxIcon.Error);
            }
        }
    }
}
