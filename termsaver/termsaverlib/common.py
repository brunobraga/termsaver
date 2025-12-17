###############################################################################
#
# file:     common.py
#
# Purpose:  holds common helper functions used by termsaver code.
#
# Note:     This file is part of Termsaver application, and should not be used
#           or executed separately.
#
###############################################################################
#
# Copyright 2012 Termsaver
#
# Licensed under the Apache License, Version 2.0 (the "License"); you may
# not use this file except in compliance with the License. You may obtain
# a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS, WITHOUT
# WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the
# License for the specific language governing permissions and limitations
# under the License.
#
###############################################################################
"""
Holds common functionality used by termsaver screens.
"""

#
# Python build-in modules
#
import os
import sys
import traceback
from html.parser import HTMLParser
import subprocess
import re
import time
import json


def is_windows():
    """
    Returns True if the environment is Microsoft Windows.
    """
    return sys.platform == "win32"


def is_macos():
    """
    Returns True if the environment is Microsoft Windows.
    """
    return sys.platform == "darwin"


def prettify_exception(ex):
    """
    Outputs the exception with its stack trace within separator lines.
    """
    error_message = ""
    if hasattr(ex, 'message'):
        error_message = ex.message
    else:
        error_message = ex
    print ("""
===================================
Exception: (%s) %s
%s
===================================
""" % (ex.__class__.__name__, error_message, traceback.format_exc()))


def get_app_dir():
    """
    Retrieves the termsaver main directory based on current operating system.

    For Windows machines, this should be something like:

        <root>\Documents and Settings\<user>\Application Data\termsaver

    For Unix machines, it will be:

        /home/<user>/.termsaver/
    """
    if is_windows():
        path = os.path.join(os.environ['APPDATA'], "termsaver")
    else:
        path = os.path.join(os.environ['HOME'], ".termsaver")

    # create if applicable
    if not os.path.exists(path):
        # permission errors here will just propagate error
        os.mkdir(path)

    return path


def get_temp_dir():
    """
    Retrieves the temporary based on current operating system.

    For Windows machines, this should be something like:

        <root>\Documents and Settings\<user>\Local Settings\Temp

    For Unix machines, it will be:

        /tmp/

    """
    if is_windows():
        path = os.environ['TMP']
    else:
        path = "/tmp"

    return path


def unescape_string(escaped_text):
    """
    Unescape strings. This is useful for cases when data that needs to be
    displayed on screen is escaped for HTML or database stuff.

    Additional replacing is taken here, such as some HTML tags:

        * <br>, replaced to \n
    """
    unescaped = escaped_text
    try:
        unescaped = HTMLParser.HTMLParser().unescape(escaped_text)
        # replace most common HTML data
        unescaped = unescaped.replace('<br>', '\n')
        unescaped = unescaped.replace('<br/>', '\n')
        unescaped = unescaped.replace('<br />', '\n')
        # unescaped = unescaped.decode('string_escape')
    except:
        #
        # If there were errors here, just ignore them and try to give back
        # the string the best it could do
        #
        pass
    return unescaped


def get_day_suffix(day):
    """
    Returns the suffix of the day, such as in 1st, 2nd, ...
    """
    if day in (1, 21, 31):
        return 'st'
    elif day in (2, 12, 22):
        return 'nd'
    elif day in (3, 23):
        return 'rd'
    else:
        return 'th'


def execute_shell(cmd, ignore_errors=False):
    """
    Simple routine to execute shell commands.
    If `ignore_errors` is false (default) errors here will be thrown, and
    must be treated individually, to ensure proper message to end-user.

    The `cmd` argument must be an array, formatted for subprocess.Popen.
    If you are not sure on how to do that, just use:  shlex.split(string).
    """
    try:
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                stdout=subprocess.PIPE, close_fds=True)
        out, __ = p.communicate()
    except Exception as e:
        if not ignore_errors:
            raise e
    return out.rstrip()


def strip_html(text):
    """
    Simple regex that cleans a string of any HTML tags (for terminal output,
    there isn't much sense to have them printed anyway).
    """
    return re.sub('<[^<]+?>', '', text)

def get_win_counters(sleep_delay, ignore_errors=False):
    """Returns a dictionary of Windows Performance Counters.
    
    The `sleep_delay` is required to calculate some counters over a time.
    
    this uses the Get-Counter powershell cmdlet to get the values rather than typeperf"""
    try:
        ps_script = f"""
            $samples = Get-Counter '\\Processor(_Total)\\% Processor Time' -SampleInterval {int(sleep_delay)} -MaxSamples 2
            $cpu = $samples.CounterSamples[1].CookedValue

            $memTotalBytes = (Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory
            $memAvailableBytes = (Get-Counter '\\Memory\\Available Bytes').CounterSamples.CookedValue
            $memUsedPercent = (($memTotalBytes - $memAvailableBytes) / $memTotalBytes) * 100

            @{{
                cpu = [math]::Round($cpu, 2)
                mem_used_percent = [math]::Round($memUsedPercent, 2)
                mem_total_mb = [math]::Round($memTotalBytes / 1MB, 2)
            }} | ConvertTo-Json -Compress
            """


        proc = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps_script],
            capture_output=True,
            text=True
        )
        print(proc.stdout)
        output = proc.stdout.strip()
        output_dict = json.loads(output)

        return {
            'cpu': output_dict['cpu'],
            'mem_used_percent': output_dict['mem_used_percent'],
            'mem_total_mb': output_dict['mem_total_mb']
        }

    except Exception as e:
        if not ignore_errors:
            raise e




def get_cpu_usage(sleep_delay, ignore_errors=False):
    """
    0-100 float value of CPU usage across all cores.
    0 means no CPU usage, 100 means full CPU usage.

    The `sleep_delay` is required to calculate the CPU usage over a time and exists for uniformity
    across different operating systems.

    use the get_win_counters function for windows instead - Elementus
    """
    try:    
        if is_windows():
            # Windows implementation by Elementus

            # This is a stub, but im keeping it in for structure uniformity

            # we cant use awk on windows so we keep it simple with typeperf and regular pyhton parsing
            # also this wasnt hard - Elementus
            ps = subprocess.Popen(
            ['typeperf', r'\Processor(_Total)\% Processor Time', '-sc', '1', '-si', str(int(sleep_delay))],
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True
            )

            output, _ = ps.communicate()

            lines = output.splitlines()
            print(lines)

            # example line:['', '"(PDH-CSV 4.0)","\\\\WIN-MACHINE-NAME\\Processor(_Total)\\% Processor Time"', '"12/17/2025 22:23:25.262","6.073172"', 'Exiting, please wait...                         ', 'The command completed successfully.', '', '']

            # notice how the line BEFORE the exiting line is the one we want. this means we need to find the exiting line first
            last_line = ''
            for line in lines:
                if 'Exiting, please wait' in line:
                    break
                last_line = line
            data = last_line


            # CSV format: 
            cpu_str = data.split(',')[1].strip().replace('"', '')

            # Handle comma decimal locales
            cpu_str = cpu_str.replace(',', '.')

            return float(cpu_str)

            
        elif is_macos():
            ps = subprocess.Popen(['ps', '-A', '-o %cpu'], stdout=subprocess.PIPE)
            cpu = subprocess.check_output(('awk', '{s+=$1} END {print s "%"}'), stdin=ps.stdout)
            ps.wait()
            time.sleep(sleep_delay) # required to simulate same in linux
            return float(cpu.strip()[:-1])

        else:
            # linux
            def getTimeList():
                statFile = open("/proc/stat", "r")
                timeList = statFile.readline().split(" ")[2:6]
                statFile.close()
                for i in range(len(timeList))  :
                    timeList[i] = int(timeList[i])
                return timeList
            def deltaTime()  :
                x = getTimeList()
                time.sleep(sleep_delay)
                y = getTimeList()
                for i in range(len(x))  :
                    y[i] -= x[i]
                return y
            dt = deltaTime()
            if sum(dt) > 0:
                cpu = 100 - (dt[len(dt) - 1] * 100.00 / sum(dt))
            else:
                cpu = 0

            return cpu

    except Exception as e:
        if not ignore_errors:
            raise e
        else:
            return 0


def get_mem_usage(ignore_errors=False):
    """
    Returns a tuple with current memory usage percentage and total memory in MB.
    The `ignore_errors` argument indicates whether errors should be ignored
    or raised to the caller.
    """
    try:    
        if is_windows():
            # Windows implementation by Elementus
            
            ps = subprocess.Popen(
            ['typeperf', r'\Memory\Committed Bytes', '-sc', '1'],
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True
            )
            output, _ = ps.communicate()
            lines = output.splitlines()
            # example line:['', '"(PDH-CSV 4.0)","\\\\WIN-MACHINE-NAME\\Memory\\Available MBytes"', '"12/17/2025 22:23:25.262","16384.000000"', 'Exiting, please wait...                         ', 'The command completed successfully.', '', '']
            
            # same bs as cpu - find the line before exiting
            last_line = ''
            for line in lines:
                if 'Exiting, please wait' in line:
                    break
                last_line = line
            data = last_line

            # CSV format:
            mem_str = data.split(',')[1].strip().replace('"', '')

            # Handle comma decimal locales
            mem_str = mem_str.replace(',', '.')


            # next bit is getting total memory, same approach as above
            ps_total = subprocess.Popen(
            ['typeperf', r'\Memory\Commit Limit', '-sc', '1'],
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True
            )
            output_total, _ = ps_total.communicate()
            lines_total = output_total.splitlines()
            # example line:['', '"(PDH-CSV 4.0)","\\\\WIN-MACHINE-NAME\\Memory\\Commit Limit"', '"12/17/2025 22:23:25.262","33554432.000000"', 'Exiting, please wait...                         ', 'The command completed successfully.', '', '']
            
            last_line_total = ''
            for line in lines_total:
                if 'Exiting, please wait' in line:
                    break
                last_line_total = line
            data_total = last_line_total
            # CSV format:
            mem_str_total = data_total.split(',')[1].strip().replace('"', '')
            # Handle comma decimal locales
            mem_str_total = mem_str_total.replace(',', '.')

            # convert values to MB
            mem_str = float(mem_str) / (1024 * 1024)
            mem_str_total = float(mem_str_total) / (1024 * 1024)

            # compute percentage used (committed / total)
            if mem_str_total > 0:
                mem_percent = (mem_str / mem_str_total) * 100.0
            else:
                mem_percent = 0.0

            # god i hate windows but at least this works - Elementus
            return (round(float(mem_percent), 2), float(mem_str_total))

        elif is_macos():

            vm = subprocess.Popen(['vm_stat'], stdout=subprocess.PIPE).communicate()[0] #.decode()
            vmLines = vm.split('\n')
            sep = re.compile(':[\s]+')
            vmStats = {}
            for row in range(1,len(vmLines)-2):
                rowText = vmLines[row].strip()
                rowElements = sep.split(rowText)
                vmStats[(rowElements[0])] = int(rowElements[1].strip('\.')) * 4096

            total_mem = (vmStats["Pages wired down"]+vmStats["Pages active"]+vmStats["Pages inactive"]+vmStats["Pages free"])/1024/1024
            curr_mem = (vmStats["Pages inactive"]+vmStats["Pages free"]) * 100 / (vmStats["Pages wired down"]+vmStats["Pages active"]+vmStats["Pages inactive"]+vmStats["Pages free"])

            return (curr_mem, total_mem)

        else:
            # linux
            re_parser = re.compile(r'^(?P<key>\S*):\s*(?P<value>\d*)\s*kB')
            mem_info = {}
            for line in open('/proc/meminfo'):
                match = re_parser.match(line)
                if not match:
                    continue # skip lines that don't parse
                key, value = match.groups(['key', 'value'])
                if key not in ('MemTotal', 'MemFree'):
                    continue
                mem_info[key] = int(value)

            total_mem = mem_info['MemTotal'] / 1024
            curr_mem = (mem_info['MemTotal'] - mem_info['MemFree']) * 100 / mem_info['MemTotal']

            return (curr_mem, total_mem)

    except Exception as e:
        if not ignore_errors:
            raise e
        else:
            return (0,0)




