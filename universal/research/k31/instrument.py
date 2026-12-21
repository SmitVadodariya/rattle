"""Augment only the disposable observer, preserving the compiled application."""
from pathlib import Path
import sys
target,helper=map(Path,sys.argv[1:]);s=target.read_text()
needle='    let (point, origin, root, argument, destination, loan, after)=result?;'; assert s.count(needle)==1
s=s.replace(needle,'    let (_, _, _, lifetime) = loan?;\n'+needle+'\n    trace_loan_moments(function, &solution, solved, lifetime, point)?;')
target.write_text(s+'\n'+helper.read_text())
