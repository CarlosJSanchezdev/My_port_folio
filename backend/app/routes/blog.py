from datetime import datetime, timezone

from flask import Blueprint, current_app, jsonify, request

from app import db
from app.api_utils import error_response, json_body
from app.models.blog import BlogPost
from app.services.jwt_service import admin_required

bp = Blueprint('blog', __name__)

EXCERPT_MAX_LENGTH = 200


def _build_excerpt(data):
    excerpt = data.get('excerpt')
    if excerpt:
        return excerpt[:EXCERPT_MAX_LENGTH]
    content = data['content']
    if len(content) <= EXCERPT_MAX_LENGTH:
        return content
    return content[:EXCERPT_MAX_LENGTH - 3] + '...'


@bp.route('/', methods=['GET'])
def get_blog_posts():
    try:
        published_only = request.args.get('published', 'true').lower() == 'true'
        tag = request.args.get('tag')

        query = BlogPost.query

        if published_only:
            query = query.filter_by(published=True)

        if tag:
            query = query.filter(BlogPost.tags.contains(tag))

        posts = query.order_by(BlogPost.published_at.desc()).all()

        return jsonify({
            "success": True,
            "data": [post.to_dict() for post in posts],
            "count": len(posts),
        })

    except Exception:
        current_app.logger.exception("Error listing blog posts")
        return error_response("No se pudieron obtener los artículos", 500)


@bp.route('/', methods=['POST'])
@admin_required
def create_blog_post():
    data = json_body()
    if data is None:
        return error_response("Cuerpo JSON inválido", 400)

    if not data.get('title') or not data.get('content'):
        return error_response("Title and content are required", 400)

    try:
        slug = data.get('slug') or data['title'].lower().replace(' ', '-')

        post = BlogPost(
            title=data['title'],
            content=data['content'],
            excerpt=_build_excerpt(data),
            slug=slug,
            featured_image=data.get('featured_image'),
            published=data.get('published', False),
            tags=','.join(data.get('tags', [])),
            read_time=data.get('read_time', 5),
        )

        if post.published and not post.published_at:
            post.published_at = datetime.now(timezone.utc).replace(tzinfo=None)

        db.session.add(post)
        db.session.commit()

        return jsonify({
            "success": True,
            "data": post.to_dict(),
            "message": "Blog post created successfully",
        }), 201

    except Exception:
        db.session.rollback()
        current_app.logger.exception("Error creating blog post")
        return error_response("No se pudo crear el artículo", 500)


@bp.route('/<slug>', methods=['GET'])
def get_blog_post(slug):
    post = BlogPost.query.filter_by(slug=slug).first()
    if post is None:
        return error_response("Artículo no encontrado", 404)
    return jsonify({"success": True, "data": post.to_dict()})
