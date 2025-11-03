
import numpy as np
from SRtools import sr_mcmc as srmc
import argparse
from SRtools import config_lib as cl
import os
import subprocess
import datetime
import re
from SRtools import cluster_utils as cu

def main():
    parser = argparse.ArgumentParser(description="A script that processes command line arguments.")
    parser.add_argument("config_path", type=str, help="the path to the config file to get params from. Supports folder with .ini files or a .xlsx Excel file.")
    parser.add_argument("specific_configs_path", type=str, help="path to a file with comma-separated configuration names (used for Excel).")
    parser.add_argument("--no-submit", action="store_true", help="do not submit cluster jobs; only parse and print config values")

    args = parser.parse_args()
    with open(args.specific_configs_path, 'r') as f:
        specific_configs_content = f.read().strip()
        if specific_configs_content:
            specific_configs_list = [name.strip() for name in specific_configs_content.split(',')]
        else:
            specific_configs_list = []


    
    config_path = args.config_path

    # Support both legacy INI configs (folder of .ini files) and Excel .xlsx configs
    is_excel = config_path.lower().endswith('.xlsx') or config_path.lower().endswith('.xls')

    if is_excel:
        if not specific_configs_list:
            raise ValueError("When using an Excel config, specific_configs_path must contain at least one configuration name (column header).")
        # For now, use the first requested configuration name
        config_name = specific_configs_list[0]
        config = cl.read_excel_config(config_path, config_name)
        cfg = cl.config_to_dict(config, mcmc_convert=True)
        # Extract values from dict to mirror the legacy behavior
        nsteps = int(cfg['nsteps'])
        npeople = int(cfg['npeople'])
        t_end = int(cfg['t_end'])
        n_jobs = int(cfg['n_jobs'])
        nwalkers = int(cfg['nwalkers'])
        job_name = str(cfg['job_name'])
        memory = str(cfg['initial_memory'])
        h5_file = str(cfg['h5_file_name'])
        folder = str(cfg['folder'])
        name = str(cfg['name'])
        run_file_mcmc = str(cfg['run_file_mcmc'])
        n_mcmc_steps = int(cfg['n_mcmc_steps'])
        queue = str(cfg['queue'])
        # mcmc may come as bool via config_to_dict, or str
        mcmc = bool(cfg['mcmc']) if isinstance(cfg['mcmc'], bool) else str(cfg['mcmc']).lower() == 'true'
    else:
        config = cl.read_configs(config_path)
        nsteps = int(config.get('DEFAULT', 'nsteps'))
        npeople = int(config.get('DEFAULT', 'npeople'))
        t_end = int(config.get('DEFAULT', 't_end'))
        n_jobs = int(config.get('DEFAULT', 'n_jobs'))
        nwalkers = int(config.get('DEFAULT', 'nwalkers'))
        nsteps = int(config.get('DEFAULT', 'nsteps'))
        job_name = config.get('DEFAULT', 'job_name')
        memory = config.get('DEFAULT', 'initial_memory')
        h5_file = config.get('DEFAULT', 'h5_file_name')
        folder = config.get('DEFAULT', 'folder')
        name = config.get('DEFAULT', 'name')
        run_file_mcmc = config.get('DEFAULT', 'run_file_mcmc')
        n_mcmc_steps = int(config.get('DEFAULT', 'n_mcmc_steps'))
        queue = config.get('DEFAULT', 'queue')
        mcmc = config.getboolean('DEFAULT', 'mcmc')



    # Create submission structure unless running with --no-submit
    if not args.no_submit:
        # Create a subfolder for the current submission date
        submission_date = datetime.datetime.now().strftime("%d_%m_%Y")
        submission_folder = os.path.join(folder, f"{name}_submit_{submission_date}")
        cl.add_submition_folder(config, submission_folder, config_path)
        os.makedirs(submission_folder, exist_ok=True)
        
        # Create subfolders for output files
        out_folder = os.path.join(submission_folder, "out_files")
        os.makedirs(out_folder, exist_ok=True)
        e_folder = os.path.join(submission_folder, "e_files")
        os.makedirs(e_folder, exist_ok=True)
        
        log_folder = os.path.join(submission_folder, "log")
        os.makedirs(log_folder, exist_ok=True)
    else:
        submission_folder = None
        out_folder = None
        e_folder = None
        log_folder = None


    if mcmc and not args.no_submit:
        #create MCMC specific folders
        h5_folder = os.path.join(submission_folder, "h5_files")
        os.makedirs(h5_folder, exist_ok=True)
        out_mcmc = os.path.join(out_folder, f"out_files_mcmc")
        os.makedirs(out_mcmc, exist_ok=True)
        e_mcmc = os.path.join(e_folder, f"e_files_mcmc")
        os.makedirs(e_mcmc, exist_ok=True)

        # Send array job to LSF cluster
        job = f"bsub -J \"{job_name}[1-{n_jobs}]\" -R 'rusage[mem={memory}GB]' -oo {out_mcmc}/%J_%I.o -eo {e_mcmc}/%J_%I.e -q {queue} {run_file_mcmc} {log_folder} {config_path} {h5_folder}" 
        output = subprocess.run(job, shell=True, capture_output=True, text=True)
        print('mcmc')
        print(output.stdout)
        job_id = re.search(r'Job <(\d+)>', output.stdout).group(1)
        subject = f"Job {job_name} {job_id} ended" 
        cu.send_email(subject=subject, message=f"stdout: {output.stdout}", when_a_jobe_ends=job_id)
    elif mcmc and args.no_submit:
        print("--no-submit specified; skipping cluster submission.")


    print("config_path: ",args.config_path) 
    if is_excel:
        print("excel_config_name: ", specific_configs_list[0] if specific_configs_list else "")
    print("nsteps: ",nsteps)
    print("npeople: ",npeople)
    print("nsteps: ",nsteps)
    print("t_end: ",t_end)
    print("n_jobs: ",n_jobs)
    print("nwalkers: ",nwalkers)
    print("n_mcmc_steps: ",n_mcmc_steps)
    print("job_name: ",job_name)
    print("memory: ",memory)
    print("h5_file: ",h5_file)
    print("folder: ",folder)
    


if __name__ == "__main__":
    main()