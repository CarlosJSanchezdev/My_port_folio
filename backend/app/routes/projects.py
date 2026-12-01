from flask import Blueprint, current_app, jsonify, request

from app import db
from app.api_utils import error_response, json_body
from app.models.projects import Project
from app.services.jwt_service import admin_required

bp = Blueprint('projects', __name__)


@bp.route('/', methods=['GET'])
def get_projects():
    try:
        category = request.args.get('category')
        featured = request.args.get('featured')

        query = Project.query

        if category:
            query = query.filter_by(category=category)
        if featured:
            query = query.filter_by(is_featured=True)

        projects = query.order_by(Project.created_at.desc()).all()

        return jsonify({
            "success": True,
            "data": [project.to_dict() for project in projects],
            "count": len(projects),
        })

    except Exception:
        current_app.logger.exception("Error listing projects")
        return error_response("No se pudieron obtener los proyectos", 500)


@bp.route('/', methods=['POST'])
@admin_required
def create_project():
    data = json_body()
    if data is None:
        return error_response("Cuerpo JSON inválido", 400)

    if not data.get('title') or not data.get('description'):
        return error_response("Title and description are required", 400)

    try:
        project = Project(
            title=data['title'],
            description=data['description'],
            github_url=data.get('github_url'),
            live_demo_url=data.get('live_demo_url'),
            technologies=','.join(data.get('technologies', [])),
            featured_image=data.get('featured_image'),
            category=data.get('category', 'web'),
            is_featured=data.get('is_featured', False),
        )

        db.session.add(project)
        db.session.commit()

        return jsonify({
            "success": True,
            "data": project.to_dict(),
            "message": "Project created successfully",
        }), 201

    except Exception:
        db.session.rollback()
        current_app.logger.exception("Error creating project")
        return error_response("No se pudo crear el proyecto", 500)


@bp.route('/<int:project_id>', methods=['GET'])
def get_project(project_id):
    project = db.get_or_404(Project, project_id)
    return jsonify({"success": True, "data": project.to_dict()})


@bp.route('/<int:project_id>', methods=['PUT'])
@admin_required
def update_project(project_id):
    project = db.get_or_404(Project, project_id)
    data = json_body()
    if data is None:
        return error_response("Cuerpo JSON inválido", 400)

    try:
        project.title = data.get('title', project.title)
        project.description = data.get('description', project.description)
        project.github_url = data.get('github_url', project.github_url)
        project.live_demo_url = data.get('live_demo_url', project.live_demo_url)
        project.featured_image = data.get('featured_image', project.featured_image)
        project.category = data.get('category', project.category)
        project.is_featured = data.get('is_featured', project.is_featured)

        if 'technologies' in data:
            project.technologies = ','.join(data['technologies'])

        db.session.commit()

        return jsonify({
            "success": True,
            "data": project.to_dict(),
            "message": "Project updated successfully",
        })

    except Exception:
        db.session.rollback()
        current_app.logger.exception("Error updating project %s", project_id)
        return error_response("No se pudo actualizar el proyecto", 500)


@bp.route('/<int:project_id>', methods=['DELETE'])
@admin_required
def delete_project(project_id):
    project = db.get_or_404(Project, project_id)
    try:
        db.session.delete(project)
        db.session.commit()

        return jsonify({
            "success": True,
            "message": "Project deleted successfully",
        }), 200

    except Exception:
        db.session.rollback()
        current_app.logger.exception("Error deleting project %s", project_id)
        return error_response("No se pudo borrar el proyecto", 500)
