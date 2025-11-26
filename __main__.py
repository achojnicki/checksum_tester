import concurrent.futures
from hashlib import sha256
from os import listdir
from pathlib import Path
from threading import Thread, Lock
from sys import exit
from time import time
from yaml import dump


BLACKLIST=["OneDrive"]

class checksum_tester:
	def __init__(self):
		self._active=True
		self._finished=False

		self._files={}
		self._files_to_scan=[]

		self._print_lock=Lock()
		self._files_lock=Lock()
		self._files_to_scan_lock=Lock()

		with concurrent.futures.ThreadPoolExecutor(max_workers=11) as executor:
			executor.submit(self.scan_dir)

			for x in range(10):
				executor.submit(self._file_checker_thread)
			executor.shutdown(wait=True)

		print(self._files)
		print('finished calculating checksums. saving report...')
		self.save_report()
		print('saved')

	def save_report(self):
		with open('report.yaml','w') as config_file:
			dump(self._files, config_file)

	def check_file(self, file_path:Path):
		try:
			with open(file_path, 'rb') as file:
				data=file.read()

			sha_hash=sha256(data).hexdigest()
			with self._print_lock:
				print(file_path.absolute(), sha_hash)

			with self._files_lock:
				self._files[str(file_path)]=sha_hash


		except Exception as e:
			with self._print_lock:
				print(e)
			with self._files_lock:
				self._files[str(file_path)]=str(e)

	def _file_checker_thread(self):
		while self._active:
			if len(self._files_to_scan)>0:
				item=self._files_to_scan[0]
				with self._files_to_scan_lock:
					del self._files_to_scan[self._files_to_scan.index(item)]
				self.check_file(item)

				
			if self._finished and len(self._files_to_scan)==0:
				exit()

	def scan_dir(self,root_path:Path=Path("C:\\")):
		try:
			content=listdir(root_path)
			for item in content:
				path=root_path.joinpath(item).absolute()
				#with self._print_lock:
					#print('scanning dir:', path.absolute())
				if path.is_dir() and not item in BLACKLIST:
					self.scan_dir(path)

				elif path.is_file:
					with self._files_to_scan_lock:
						self._files_to_scan.append(path)

			if root_path == Path("C:\\"):
				self._finished=True

		except KeyboardInterrupt:
			raise

		except:
			pass
			
scanner=checksum_tester()