from flask import Blueprint, request, jsonify
from datetime import datetime

social_bp = Blueprint('social', __name__)

# In-memory store for basic social features (development)
_POSTS = []
_COMMENTS = {}
_FRIENDS = {}

@social_bp.route('/api/social/feed', methods=['GET'])
def get_feed():
    try:
        return jsonify({'posts': _POSTS}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@social_bp.route('/api/social/post', methods=['POST'])
def create_post():
    try:
        data = request.get_json() or {}
        username = data.get('username', 'anonymous')
        content = data.get('content', '').strip()
        if not content:
            return jsonify({'error': 'content is required'}), 400
        post = {
            'id': len(_POSTS) + 1,
            'username': username,
            'content': content,
            'likes': 0,
            'created_at': datetime.utcnow().isoformat()
        }
        _POSTS.insert(0, post)
        return jsonify({'post': post}), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@social_bp.route('/api/social/comment', methods=['POST'])
def add_comment():
    try:
        data = request.get_json() or {}
        post_id = data.get('post_id')
        username = data.get('username', 'anonymous')
        content = data.get('content', '').strip()
        if not post_id or not content:
            return jsonify({'error': 'post_id and content are required'}), 400
        comment = {
            'id': len(_COMMENTS.get(post_id, [])) + 1,
            'post_id': post_id,
            'username': username,
            'content': content,
            'created_at': datetime.utcnow().isoformat()
        }
        _COMMENTS.setdefault(post_id, []).append(comment)
        return jsonify({'comment': comment}), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@social_bp.route('/api/social/comments/<int:post_id>', methods=['GET'])
def list_comments(post_id):
    try:
        return jsonify({'comments': _COMMENTS.get(post_id, [])}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500
