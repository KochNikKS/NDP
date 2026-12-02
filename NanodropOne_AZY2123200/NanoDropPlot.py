import matplotlib.pyplot as mplpp
import matplotlib as mpl
import numpy as np
import warnings, logging
import base64
import sys
import os
from os import path as osp
from flask import Flask, render_template, request, jsonify
from json import loads as jload
from io import BytesIO
try:
    from waitress import serve as wserve
    waitress_installed = True
except ImportError:
    waitress_installed = False

"""
    Usage: 
        cli:
            python NanoDropPlot.py [-f | --file] [filename_1, filename_2, ... finename_n] [--path | -p] 
            [path_to_directory] [--theme | -t] [colormap]
            if --file or -f keys is not used, filename for table must be specified just after script name
            path arguments will be considered only if no table name provided.
            When one file provided, one can choose samples to display using --select with string of sample 
            names separated by ampersand (&).
            Variable "server" is used to specify the server type: 'standard' for Flask web server, 'waitress' for 
            waitress web server. 
        jupyter:
            from NanoDropPlot import jNDP
            jNDP(fname='NanoDrop_table_filename', [theme=colormap], [selected_samples=(sample_1, sample_2, ..., sample_n)])
        
        If filename (`file` argument) is not specified, the program will search for the newest table file 
        in the current directory. 

        Color maps could be specified from the matplotlib sequential colormaps list using the `theme` argument
"""

info = '''
    Usage: 
        cli:
            python NanoDropPlot.py [-f | --file] [filename_1, filename_2, ... finename_n] [--path | -p] 
            [path_to_directory] [--theme | -t] [colormap]
            if --file or -f keys is not used, filename for table must be specified just after script name
            path arguments will be considered only if no table name provided.
            When one file provided, one can choose samples to display using --select with string of sample 
            names separated by ampersand (&).
            Variable "server" is used to specify the server type: 'standard' for Flask web server, 'waitress' for 
            waitress web server. 
        jupyter:
            from NanoDropPlot import jNDP
            jNDP(fname='NanoDrop_table_filename', [theme=colormap], [selected_samples=(sample_1, sample_2, ..., sample_n)])
        
        If filename (`file` argument) is not specified, the program will search for the newest table file 
        in the current directory. 

        Color maps could be specified from the matplotlib sequential colormaps list using the `theme` argument: 
            
        `Greys`: A range of shades of grey, from black to white
        `Purples`: Different shades of purple, from light to dark
        `Blues`: A range of blues, from pale to dark
        `Greens`: Various shades of green, from light to dark
        `Oranges`: A range of shades of orange, from light to dark
        `Reds`: Different shades of red, from light to dark
        `YlOrBr`: A transition from yellow to orange to brown
        `YlOrRd`: A transition from yellow to orange to red
        `OrRd`: A range of shades of orange and red, from light orange to dark red
        `PuRd`: A transition from purple to red
        `RdPu`: A range of shades of red and purple, from light red to dark purple
        `BuPu`: A transition from blue to purple
        `GnBu`: A range of shades of green and blue, from light green to dark blue
        `PuBu`: A transition from purple to blue
        `YlGnBu`: A transition from yellow to green to blue
        `PuBuGn`: A transition from purple to blue to green
        `BuGn`: A transition from blue to green
        `YlGn`: A transition from yellow to green
        `binary`: A simple black and white scheme
        `gist_yarg`: A scheme with yellow, cyan, and magenta (no clear direction)
        `gist_gray`: A range of shades of grey, from black to white with a slight blue tint
        `gray`: A range of shades of grey, from black to white
        `bone`: A range of shades of white and black, from black to white
        `pink`: A scheme with a single shade of pink (no clear direction)
        `spring`: A scheme with pastel colors (no clear direction)
        `summer`: A vibrant scheme with bright colors (no clear direction)
        `autumn`: A range of earthy tones, from brown to green
        `winter`: A scheme with blues and whites, from light blue to dark blue
        `cool`: A range of blues and whites, from light blue to dark purple with a slight purple tint
        `Wistia`: A scheme with a range of soft colors (no clear direction)
        `hot`: A scheme with black, white, and red, from black to red
        `afmhot`: A range of shades of orange and red, from light orange to dark red with a slight yellow tint
        `gist_heat`: A scheme with black, white, and red, from black to red
        `copper`: A range of shades of orange and red, from light orange to dark red with a slight golden tint
        `hsv`: A color map that transitions through the entire HSV color wheel, from red to yellow to green to blue to 
        purple
        '''

app = Flask(__name__, static_folder='static')
app.logger.setLevel(logging.ERROR)


def parse_cli_args(args):
    arg_dict = {'unnamed': [], 'switches': []}
    i = 1
    while i < len(args):       
        
        if args[i] in ['--help', '-h', '--web']:  # add another switches if you need them
            arg_dict['switches'].append(args[i])
            i += 1
            continue
            
        if args[i].startswith('-') and '=' not in args[i] and i + 1 < len(args) and not args[i+1].startswith('-'):
            key = args[i].strip('-')
            value = args[i+1]
            i += 2
            arg_dict[key] = value      
        elif args[i].startswith('-') and '=' in args[i]:
            key, value = args[i].strip('-').split('=')
            i += 1
            arg_dict[key] = value
        elif not args[i].startswith('-'):
            arg_dict['unnamed'].append(args[i])
            i += 1
        else:
            i += 1
    return arg_dict


def altget(keys, default, dictionary):
    common_keys = list(set(dictionary.keys()) & set(keys))
    return dictionary[common_keys[0]] if common_keys else default
        

def multi_get(keys, defaults, dictionary):
    return tuple(dictionary.get(key, default) for key, default in zip(keys, defaults))


def script_dir():
    return osp.dirname(osp.abspath(sys.argv[0]))


def dirLastTable(path=None):    
    dir_name = script_dir() if path is None else path
    filelist = [name for name in
                map(lambda fname: osp.join(dir_name, fname), os.listdir(dir_name) if dir_name else os.listdir()) if
                correct_file(name)]
    if len(filelist):
        return osp.abspath(max(filelist, key=osp.getmtime))
    else:
        return None


# def is_jup():
#     try:
#         return 'ZMQInteractiveShell' == get_ipython().__class__.__name__
#     except:
#         return False


def spectr_conc(A260=1, A320=1, dilution=1, val_list=()):
    if len(val_list) == 3:
        A260, A280, A320 = val_list
    mass_const = 50  # ug/ml
    c = (A260 - A320) * dilution * mass_const
    return c  # ug/ml = ng / ul


def get_main_values(d, keys):
    return [d[key] for key in keys]


def vgaloline(axis, x, ymin, ymax, color, linestyle, linewidth):
    axis.vlines(x=x, ymin=ymin, ymax=ymax, color='white',  linewidth=linewidth+2, alpha=0.2)
    axis.vlines(x=x, ymin=ymin, ymax=ymax, color=color, linestyle=linestyle, linewidth=linewidth)


def correct_file(filename: str):
    if not osp.exists(filename):
        print(f'The file {filename} does not exist')
        return False
    else:
        return filename.endswith('table.tsv') or filename.endswith('table.csv')


def process_ND_data(**args):
    """
    fname: str - table file name (if no datastr passed)
    datastr: str - table data in str format (if no fname passed)
    theme: str - colormap from matplotlib
    select: list | tuple - list or tuple of sample names checked to plot
    """

    tablename = args.get('fname', '')  # workdirLastTable())
    datastr = args.get('datastr', '')
    theme_name = args.get('theme', 'Blues')
    choosen_samples = args.get('select', [])
    
    if tablename or datastr:
        if tablename and not datastr:
            separator = '\t' if tablename.endswith('.tsv') else ',' if tablename.endswith('.csv') else ''
            if separator:
                with open(osp.abspath(tablename), 'r') as table_file:
                    table_lines = table_file.readlines()    
            else:
                warnings.warn('Only tsv and csv files are supported')
                return None

        elif datastr and not tablename:
            separator = '\t' if '\t' in datastr else ','
            table_lines = datastr.split('\n')
            
        else:
            raise Exception('fname and tablestr sould not both be passed. Only one of them allowed.')
        
        try:
            header = table_lines[2].split(separator)
            table_lines = table_lines[3:]
            
            samples = map(lambda string_line: string_line.split(separator), table_lines)
            samples_final = {'XAxis': list(map(float, header[6:])), 'Samples_data': []}
            for sample_number, sample in enumerate(samples):  
                sample_data = {key: sample[num] for num, key in enumerate(['Date and Time',	
                                                                            'Sample Name',
                                                                            'A260/A280',
                                                                            'A260/A230',
                                                                            'A260',
                                                                            'A280'])}
                sample_data['Sample Name'] = sample_data['Sample Name'] if sample_data['Sample Name'] else f'sample-{sample_number}'
                sample_data['values'] = list(map(float, sample[6:]))
                samples_final['Samples_data'].append(sample_data)

            # default behavior for empty choosen_samples list
            all_samples = [sample['Sample Name'] for sample in samples_final['Samples_data']]
            choosen_samples = choosen_samples if choosen_samples else all_samples

            # colors deduced using matplotlib colormap, which is defined by theme_name
            coloring = mpl.colormaps[theme_name](np.linspace(0.4, 1, len(choosen_samples))) # len(samples_final['Samples_data'])
            
            # table
            axis = samples_final['XAxis']
            used_names, concs, ratio1, ratio2 = [], [], [], []
            date = ''
            for num, sample in enumerate(samples_final['Samples_data']):
                # name = sample['Sample Name'] if sample['Sample Name'] else f'sample-{num+1}'
                if sample['Sample Name'] in choosen_samples:
                    vt = dict(zip(axis, sample['values']))  # values table
                    conc = round(spectr_conc(A260=vt[260], A320=vt[320]), 3)
                    ratio260_280 = round((vt[260] - vt[320]) / (vt[280] - vt[320]), 2)
                    ratio260_230 = round((vt[260] - vt[320]) / (vt[230] - vt[320]), 2)
                    used_names.append(sample['Sample Name'])
                    concs.append(f'{conc} ng/ul')
                    ratio1.append(ratio260_280)
                    ratio2.append(ratio260_230)
                    date = sample['Date and Time'].split(' ')[0]

            sample_number = len(used_names)
            sample_table = list(zip(used_names, concs, ratio1, ratio2))

            table_freim_height = 0.5 * (sample_number + 1)
            plot_freim_height = 4
            figure_height = plot_freim_height + table_freim_height

            # plot
            fig, (ax, ax_table) = mplpp.subplots(
                nrows=2,
                figsize=(6, figure_height),  # Задаем ширину и динамическую высоту
                gridspec_kw=dict(height_ratios=[plot_freim_height, table_freim_height])
            )

            max260, max280, max230 = 0, 0, 0
            colors = []

            add_samples_counter = 0
            for num, sample in enumerate(samples_final['Samples_data']):
                       
                if sample['Sample Name'] in choosen_samples:
                    _, = ax.plot(samples_final['XAxis'], 
                                     sample['values'], 
                                     color=coloring[add_samples_counter], 
                                     label=sample['Sample Name'])
                    ax.fill_between(samples_final['XAxis'], 
                                    sample['values'], 
                                    color=coloring[add_samples_counter], 
                                    alpha=0.2)

                    colors.append(coloring[add_samples_counter])
                    cur260, cur280, cur230 = [np.interp(260, samples_final['XAxis'], sample['values']),
                                            np.interp(280, samples_final['XAxis'], sample['values']),
                                            np.interp(230, samples_final['XAxis'], sample['values'])]
                    max260, max280, max230 = max(max260, cur260), max(max280, cur280), max(max230, cur230)
                    add_samples_counter += 1

            x_ticks = [samples_final['XAxis'][0], 230, 260, 280, 330]  # Первое значение, 260, 280, 330
            ax.set_xticks(x_ticks)
            ax.set_xlim(min(x_ticks), max(x_ticks))
            ax.set_ylim(bottom=0)

            # ax.vlines(x=260, ymin=0, ymax=max260, color='silver', linestyle='--', linewidth=1)
            # ax.vlines(x=280, ymin=0, ymax=max280, color='silver', linestyle='--', linewidth=1)
            # ax.vlines(x=230, ymin=0, ymax=max230, color='silver', linestyle='--', linewidth=1)

            vgaloline(axis=ax, x=260, ymin=0, ymax=max260, color='silver', linestyle='--', linewidth=1)
            vgaloline(axis=ax, x=280, ymin=0, ymax=max280, color='silver', linestyle='--', linewidth=1)
            vgaloline(axis=ax, x=230, ymin=0, ymax=max230, color='silver', linestyle='--', linewidth=1)

            ax.set_title(date)
            ax.set_xlabel("10mm absorbance")
            ax.set_ylabel("Wavelength (nm)")
            ax.spines[['right', 'top']].set_visible(False)

            # print('Number of choosen_samples: ', len(choosen_samples), choosen_samples)
            atable = ax_table.table(cellText=sample_table,
                                    colLabels=['Sample', 'Conc.', '260/280', '260/230'],
                                    cellLoc='left',
                                    loc='center')
            ax_table.axis('off')
            # ax.gca().set_aspect(aspect=30)

            atable.auto_set_font_size(False)
            atable.set_fontsize(10)
            for (i, j), cell in atable.get_celld().items():
                # print(i, j)
                if i == 0:  # Это заголовки
                    cell.set_facecolor('lightblue')  # Серый фон
                    cell.set_text_props(color='black', weight='bold', ha='left')  # Белый текст, жирный
                elif j == 0:
                    cell.set_text_props(color=colors[i-1], weight='bold', ha='left')
            atable.scale(1, 1.5)
            return fig, all_samples, choosen_samples
        except Exception as e:
            warnings.warn(f'Something gone wrong at processing stage! {e}')
            return None, [], []


# noinspection PyUnboundLocalVariable
def browser_open(figure, filename):
    if 'webbrowser' not in globals():
        import webbrowser
    figure.savefig(filename, format='png', dpi=300, bbox_inches='tight')
    webbrowser.open(filename)


def main():
    arguments = parse_cli_args(sys.argv)
    theme_name = altget(('theme', 't'), 'Blues', arguments)
    cli_filename = altget(('file', 'f'), '', arguments)
    cli_path = altget(('path', 'p'), None, arguments)
    unnamed = arguments['unnamed']
    switches = arguments['switches']
    help_ = any(h in switches for h in ('--help', '-h'))
    web_run = any(arg in switches + unnamed for arg in ('--web', 'web', 'webui'))
    selected_samples = tuple(filter(None, arguments.get('--select', '').strip().split('&')))
    lastTableName = dirLastTable(path=cli_path)
    save_name = osp.join(script_dir(), '~~DNA_conc_tmp.png')
        
    if help_:
        print(info)
    elif web_run:
        server_type = arguments.get('server', 'standard')
        port = arguments.get('port', 5000)
        ip = altget(['host', 'IP', 'ip'], '0.0.0.0', arguments)
        if server_type == 'standard':
            app.run(host=ip, port=port, debug=True)
        elif server_type == 'waitress':
            wserve(app, host=ip, port=port)
        else:
            print(f'Server type {server_type} is not supported yet. Exit.')
            return None
    else:
        tables_list = tuple(filter(correct_file, unnamed if not cli_filename else unnamed + [cli_filename]))
        if not tables_list and lastTableName:
            wd = 'working' if cli_path is None else osp.abspath(cli_path)
            print(f'Table file name is not specified. The last table file in the {wd} directory will be used.')
            tables_list = (lastTableName,)            
        elif not tables_list and not lastTableName:
            tables_list = ()    
            print('No correct table file found. Exit.')
        for table_name in tables_list:
            print('processing:', table_name)
            figure, alls, choosens = process_ND_data(fname=table_name, theme=theme_name, select=selected_samples)
            print(f'Measured samples:\t{",".join(alls)}\nDisplayed:\t\t{",".join(choosens)}')
            browser_open(figure=figure, filename=save_name)
            
        
"""        
        if potential_objects:
            for filename in potential_objects:
                figure, alls, choosens = process_ND_data(fname=filename, theme=theme_name, select=selected_samples)
                print(f'Measured samples {",".join(alls)}\n Displayed: {",".join(choosens)}')
                browser_open(figure=figure, filename=save_name)
        else:
            wd = 'working' if cli_path is None else osp.abspath(cli_path)
            print(f'Table file name is not specified. The last table file in the {wd} directory will be used.')
            filename = dirLastTable(path=cli_path)
            if filename:
                figure, alls, choosens = process_ND_data(fname=filename, theme=theme_name, select=selected_samples)
                print(f'Measured samples: {",".join(alls)}\n Displayed: {",".join(choosens)}')
                browser_open(figure=figure, filename=save_name)
            else:
                print('No correct table file found. Exit.')
"""
                

def jNDP(fname='', theme='Blues', selected_samples=()):
    from IPython.display import display
    filename = fname if correct_file(fname) else dirLastTable(path='')
    if filename:
        return process_ND_data(fname=filename, theme=theme, select=selected_samples)        
    else:
        return None
   
   
@app.route('/')
def index():
    themes = [
        "Greys", "Purples", "Blues", "Greens", "Oranges", "Reds", "YlOrBr", "YlOrRd",
        "OrRd", "PuRd", "RdPu", "BuPu", "GnBu", "PuBu", "YlGnBu", "PuBuGn", "BuGn",
        "YlGn", "binary", "gist_yarg", "gist_gray", "gray", "bone", "pink", "spring",
        "summer", "autumn", "winter", "cool", "Wistia", "hot", "afmhot", "gist_heat",
        "copper", "hsv"
    ]
    return render_template('filerequest.html', themes=themes)


@app.route('/process_data', methods=['POST'])
def process_data():
    # file_to_process = request.files.get('file', None)
    # file_data = file_to_process.read().decode('utf-8')
    file_data = request.form.get('table_content')
    filename = request.form.get('filename')
    print(f'{filename} received.', file=sys.stderr)
    color_scheme = request.form.get('colorScheme', 'Blues')

    if file_data and filename:
        figure, sample_list, selected_samples = process_ND_data(datastr=file_data, theme=color_scheme, select=[])
        
        img_buffer = BytesIO()
        # table_file = file_to_process.filename

        if figure:
            figure.savefig(img_buffer, format='png', bbox_inches='tight')
            img_buffer.seek(0)
            img_base64 = base64.b64encode(img_buffer.getvalue()).decode('utf-8')
        else:
            # use particular server image instead of plot figure - noFilesUploaded.png
            with open('static/noFilesUploaded.png', 'rb') as f:
                img_base64 = base64.b64encode(f.read()).decode('utf-8')

        return jsonify({'image': img_base64, 
                        'samples': sample_list,
                        'table_file': filename,
                        'selected_samples': selected_samples
                        })


@app.route('/flt_proc_data', methods=['POST'])
def flt_proc_data():

    data_to_process = request.form
    table_content, samples_to_show, color_scheme, table_file = [data_to_process['table_content'],
                                                                jload(data_to_process['samples_to_show']),
                                                                data_to_process['colorScheme'],
                                                                data_to_process['filename']]
    print(f'{table_file} received. Samples to plot: {str(samples_to_show)}', file=sys.stderr)

    table_content = table_content.read().decode('utf-8') if type(table_content) is not str else table_content

    figure, sample_list, selected_samples = process_ND_data(datastr=table_content,
                                                            select=samples_to_show,
                                                            theme=color_scheme)
    # print('flt_proc_data', sample_list, selected_samples)
    if figure:
        img_buffer = BytesIO()
        figure.savefig(img_buffer, format='png', bbox_inches='tight')
        img_buffer.seek(0)
        img_base64 = base64.b64encode(img_buffer.getvalue()).decode('utf-8')
        data_to_return = {'image': img_base64,
                        'samples': sample_list,
                        'table_file': table_file,
                        'selected_samples': selected_samples
                        }
        # print(data_to_return)
        return jsonify(data_to_return)
    else:
        return None

if __name__ == '__main__':
    main()
