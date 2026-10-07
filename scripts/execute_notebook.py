"""Execute into an ignored review copy, preserving a clean notebook source.

Normally use nbclient and a registered con2phys kernel. --in-process uses the
current Python environment and IPython when kernel sockets are unavailable.
"""
import argparse
import os
from pathlib import Path
import nbformat


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('notebook', type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--in-process', action='store_true')
    args = parser.parse_args()
    source, target = args.notebook.resolve(), args.output.resolve()
    if source == target:
        parser.error('Choose a separate output path so source outputs stay clear.')
    root = Path(__file__).resolve().parents[1]
    nb = nbformat.read(source, as_version=4)
    for cell in nb.cells:
        if cell.cell_type == 'code':
            cell.outputs = []
            cell.execution_count = None
    target.parent.mkdir(parents=True, exist_ok=True)
    os.chdir(root)
    try:
        if args.in_process:
            from IPython.terminal.interactiveshell import TerminalInteractiveShell
            from IPython.utils.capture import capture_output
            shell = TerminalInteractiveShell.instance()
            shell.run_line_magic('matplotlib', 'inline')
            shell.display_formatter.active_types = ['text/plain', 'text/html', 'image/png', 'image/svg+xml']
            count = 0
            for cell in nb.cells:
                if cell.cell_type != 'code':
                    continue
                count += 1
                print(f'Executing code cell {count}', flush=True)
                with capture_output() as captured:
                    result = shell.run_cell(cell.source, store_history=True)
                cell.execution_count = count
                for name in ['stdout', 'stderr']:
                    text = getattr(captured, name)
                    if text:
                        cell.outputs.append(nbformat.v4.new_output('stream', name=name, text=text))
                for output in captured.outputs:
                    cell.outputs.append(nbformat.v4.new_output('display_data', data=output.data, metadata=output.metadata))
                error = result.error_before_exec or result.error_in_exec
                if error:
                    cell.outputs.append(nbformat.v4.new_output('error', ename=type(error).__name__,
                                                               evalue=str(error), traceback=[str(error)]))
                    raise error
        else:
            from nbclient import NotebookClient
            NotebookClient(nb, timeout=7200, kernel_name='con2phys',
                           resources={'metadata': {'path': str(root)}}).execute()
    finally:
        nbformat.validate(nb)
        nbformat.write(nb, target)
    print(f'Executed notebook saved to {target}')


if __name__ == '__main__':
    main()
