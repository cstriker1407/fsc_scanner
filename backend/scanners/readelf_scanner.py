import subprocess
import re
from typing import List, Dict, Optional

_DANGEROUS_HIGH = {'gets', 'system', 'popen', 'execl', 'execv', 'execle', 'execve', 'execlp', 'execvp'}
_DANGEROUS_MED = {'strcpy', 'strcat', 'sprintf', 'vsprintf', 'scanf', 'sscanf', 'strncpy', 'strncat'}
_DEBUG_SECTIONS = {
    '.debug_info', '.debug_line', '.debug_str', '.debug_abbrev',
    '.debug_aranges', '.debug_frame', '.debug_loc', '.debug_ranges',
    '.stab', '.stabstr',
}


def run_readelf(firmware_path: str) -> List[Dict]:
    hdr = _readelf(['-h', firmware_path])
    if hdr is None:
        return [_finding(firmware_path, 'binary_info', 'info', 'readelf not found (install binutils)')]
    if not hdr.strip():
        return [_finding(firmware_path, 'binary_info', 'info', 'readelf: not a valid ELF file')]

    findings = []

    # ELF header: architecture + OS/ABI
    arch, abi, entry = '', '', ''
    for line in hdr.splitlines():
        s = line.strip()
        if 'Machine:' in s:
            arch = s.split(':', 1)[1].strip()
        elif 'OS/ABI:' in s:
            abi = s.split(':', 1)[1].strip()
        elif 'Entry point' in s:
            entry = s.split(':', 1)[1].strip()
    if arch:
        findings.append(_finding(
            firmware_path, 'binary_info', 'info',
            f'架构: {arch} | OS/ABI: {abi} | 入口: {entry}',
        ))

    # Section headers — check for unstripped debug info
    sec_out = _readelf(['-S', '--wide', firmware_path]) or ''
    found_debug = [s for s in _DEBUG_SECTIONS if s in sec_out]
    if found_debug:
        findings.append(_finding(
            firmware_path, 'binary_hardening', 'warning',
            f'调试段未剥离: {", ".join(sorted(found_debug)[:6])} — 可能暴露源码路径和符号信息',
        ))
    else:
        findings.append(_finding(
            firmware_path, 'binary_hardening', 'info',
            '调试段已剥离 (未发现 .debug_* 段)',
        ))

    # Symbol table — dangerous functions
    sym_out = _readelf(['-s', '--wide', firmware_path]) or ''
    high, med = _find_dangerous_funcs(sym_out)
    if high:
        findings.append(_finding(
            firmware_path, 'dangerous_function', 'error',
            f'高危函数: {", ".join(sorted(high))} — 缓冲区溢出/命令注入风险',
        ))
    if med:
        findings.append(_finding(
            firmware_path, 'dangerous_function', 'warning',
            f'不安全字符串函数: {", ".join(sorted(med))} — 潜在缓冲区溢出',
        ))

    # Dynamic section — shared libraries
    dyn_out = _readelf(['-d', firmware_path]) or ''
    libs = re.findall(r'\(NEEDED\).*?\[([^\]]+)\]', dyn_out)
    if libs:
        findings.append(_finding(
            firmware_path, 'binary_info', 'info',
            f'动态库依赖: {", ".join(libs)}',
        ))

    return findings


def _readelf(args: list) -> Optional[str]:
    try:
        r = subprocess.run(
            ['readelf'] + args,
            capture_output=True, text=True, timeout=60, errors='replace',
        )
        return r.stdout
    except FileNotFoundError:
        return None
    except (subprocess.TimeoutExpired, Exception):
        return ''


def _find_dangerous_funcs(sym_output: str):
    high, med = set(), set()
    for line in sym_output.splitlines():
        # Symbol table entries look like: offset size FUNC ... name
        # We look for imported (UND) or defined FUNC entries
        for func in _DANGEROUS_HIGH:
            if re.search(rf'\b{re.escape(func)}(?:@|\b)', line):
                high.add(func)
        for func in _DANGEROUS_MED:
            if re.search(rf'\b{re.escape(func)}(?:@|\b)', line):
                med.add(func)
    return high, med


def _finding(fp: str, category: str, severity: str, content: str) -> Dict:
    return {
        'tool': 'readelf', 'category': category, 'severity': severity,
        'file_path': fp, 'line_number': 0, 'content': content, 'raw_output': '',
    }
