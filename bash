# Clone your repo
git clone https://github.com/TemidoRocha/Trading-Analyzer.git
cd Trading-Analyzer

# Install dependencies
pip install -r requirements.txt

# Run quick analysis
python main.py

# Full analysis with 2 years of data and charts
python main.py --period 2y --visualize --save --chart-type complete