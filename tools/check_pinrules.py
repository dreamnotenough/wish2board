"""从原生图纸只读检查引脚表与地址，默认检查示例 A、B62。"""
from pathlib import Path
import argparse
import sys
import json

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'agent'))
import boardreview


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('projects', nargs='*', type=Path, help='单页单板工程目录或 .eprj3')
    parser.add_argument('--nets', action='store_true', help='同时调用 Node.js 和 easyeda-eprj3 恢复原理图网络')
    parser.add_argument('--json', action='store_true', help='输出结构化结果')
    parser.add_argument('--tracked',action='store_true',help='检查本仓库 Git 跟踪的全部原生工程')
    args = parser.parse_args()
    if args.tracked:
        import subprocess
        names = subprocess.check_output(['git','-C',str(ROOT),'ls-files','-z','*.eprj3']).decode('utf8')
        args.projects = [ROOT/n for n in names.split('\0') if n]
        if not args.projects:
            parser.error('未找到已跟踪的工程')
    failures = 0
    results = []
    for f in args.projects or [ROOT / 'cases/A/out', ROOT / 'advanced/B62/out']:
        data = boardreview.inspect(f, with_pins=args.nets)
        manual = data['manual']
        if manual is None:
            data['errors'].append('需要单页原理图和单张 PCB')
        failures += bool(data['errors'])
        results.append(dict(project=str(f), status=data['status'], rules=manual, errors=data['errors']))
        if not args.json:
            print(f, data['status'])
            if manual:
                for row in manual['matched']:
                    print('  ', *row[:4], '脚', row[5], row[-1], row[7])
                for row in manual['pending']:
                    print('  待核对', *row)
            for problem in data['errors']:
                print('  需处理', problem)
    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        print('合计',len(results),'份，有待处理项',failures,'份')
    return int(bool(failures))


if __name__ == '__main__':
    sys.exit(main())
