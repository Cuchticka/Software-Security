from flask import Flask, render_template, request, send_file, jsonify
import os
import sys
import difflib

# Add parent directory to path to import watermarker
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import watermarker
from utils import transformations

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['OUTPUT_FOLDER'] = 'output'

# Ensure folders exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['OUTPUT_FOLDER'], exist_ok=True)

# Import alternatives from watermarker
ALTERNATIVES = watermarker.alternatives

TRANSFORMATION_MAP = {
    '1': transformations.Transformations.redudant_parentheses_in_return,
    '2': transformations.Transformations.spaces_in_assign,
    '3': transformations.Transformations.spaces_in_function_args,
    '4': transformations.Transformations.boolean_alternative,
    '5': transformations.Transformations.logical_conditions,
    '6': transformations.Transformations.redundant_ternary,
    '7': transformations.Transformations.length_expression,
    '8': transformations.Transformations.quote_type,
    '9': transformations.Transformations.import_order_change,
    '10': transformations.Transformations.redundant_parentheses_in_arithmetic,
}

@app.route('/')
def index():
    return render_template('index.html', alternatives=ALTERNATIVES)

@app.route('/transform', methods=['POST'])
def transform():
    try:
        # Get source code from textarea or file upload
        source_code = request.form.get('source_code', '')
        
        if 'file' in request.files and request.files['file'].filename:
            file = request.files['file']
            source_code = file.read().decode('utf-8')
        
        if not source_code:
            return jsonify({'error': 'No source code provided'}), 400
        
        # Get selected alternatives and bit sequence
        selected_alts = request.form.getlist('alternatives[]')  # e.g., ['1', '3', '7']
        bit_sequence = request.form.get('bit_sequence', '')
        
        if len(bit_sequence) != len(selected_alts):
            return jsonify({'error': f'Bit sequence length ({len(bit_sequence)}) must match number of selected alternatives ({len(selected_alts)})'}), 400
        
        if not all(b in '01' for b in bit_sequence):
            return jsonify({'error': 'Bit sequence must contain only 0 and 1'}), 400
        
        # Apply transformations based on selected alternatives
        transformed_code = source_code
        log = []
        
        for i, alt_key in enumerate(selected_alts):
            bit = bit_sequence[i]
            transform_func = TRANSFORMATION_MAP.get(alt_key)
            
            if transform_func:
                transformed_code = transform_func(bit, transformed_code)
                log.append(f"Alternative {alt_key} ({ALTERNATIVES[alt_key]}): bit={bit}")
            else:
                log.append(f"Alternative {alt_key}: NOT IMPLEMENTED")
        
        # Generate diff
        diff_lines = list(difflib.unified_diff(
            source_code.splitlines(keepends=True),
            transformed_code.splitlines(keepends=True),
            fromfile='Original',
            tofile='Transformed'
        ))
        
        diff_html = generate_html_diff(diff_lines)
        
        return jsonify({
            'success': True,
            'transformed_code': transformed_code,
            'diff_html': diff_html,
            'log': log
        })
    
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/download', methods=['POST'])
def download():
    try:
        transformed_code = request.form.get('code', '')
        output_path = os.path.join(app.config['OUTPUT_FOLDER'], 'watermarked_code.py')
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(transformed_code)
        
        return send_file(output_path, as_attachment=True, download_name='watermarked_code.py')
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

def generate_html_diff(diff_lines):
    """Generate HTML from diff lines"""
    html = '<div class="diff-container">'
    
    for line in diff_lines:
        line_html = line.rstrip('\n').replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
        
        if line.startswith('+') and not line.startswith('+++'):
            html += f'<div class="diff-line add">{line_html}</div>'
        elif line.startswith('-') and not line.startswith('---'):
            html += f'<div class="diff-line remove">{line_html}</div>'
        elif line.startswith('@@'):
            html += f'<div class="diff-line info">{line_html}</div>'
        else:
            html += f'<div class="diff-line context">{line_html}</div>'
    
    html += '</div>'
    return html

if __name__ == '__main__':
    app.run(debug=True, port=5000)