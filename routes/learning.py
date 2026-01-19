from flask import Blueprint, jsonify

learning_bp = Blueprint('learning', __name__)

_COURSES = [
    {'id': 1, 'title': 'Beginner: Trading Fundamentals', 'level': 'beginner', 'modules': 8},
    {'id': 2, 'title': 'Intermediate: Technical Analysis', 'level': 'intermediate', 'modules': 10},
    {'id': 3, 'title': 'Advanced: Risk Management', 'level': 'advanced', 'modules': 6},
    {'id': 4, 'title': 'AI-Guided Learning Path', 'level': 'all', 'modules': 12},
]

@learning_bp.route('/api/learning/courses', methods=['GET'])
def get_courses():
    try:
        return jsonify({'courses': _COURSES}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500
