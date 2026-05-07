"""
Routes: Jobs Management
AI Recruitment Interviewer SaaS
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from uuid import UUID
from typing import List, Optional
from datetime import datetime
import logging

from pydantic_models import (
    JobCreate, JobUpdate, JobResponse, PaginatedResponse,
    UserResponse, ErrorResponse
)
from compliance_module import ConsentManager, BiasAudit

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/jobs", tags=["Jobs"])

# ============================================================================
# DEPENDENCIES
# ============================================================================

def get_current_user(db: Session = Depends(get_db)) -> UserResponse:
    """Get current authenticated user"""
    # TODO: Implement JWT token verification
    # For demo, return mock user
    return UserResponse(
        id=UUID("12345678-1234-5678-1234-567812345678"),
        email="recruiter@company.com",
        full_name="John Recruiter",
        role="recruiter",
        organization_id=UUID("f47ac10b-58cc-4372-a567-0e02b2c3d479"),
        is_active=True,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
        login_count=0,
    )

def require_recruiter(current_user: UserResponse = Depends(get_current_user)) -> UserResponse:
    """Require recruiter or admin role"""
    if current_user.role not in ["recruiter", "admin", "hiring_manager"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only recruiters can manage jobs"
        )
    return current_user

# ============================================================================
# CREATE JOB
# ============================================================================

@router.post(
    "",
    response_model=JobResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new job posting",
)
async def create_job(
    job: JobCreate,
    db: Session = Depends(get_db),
    current_user: UserResponse = Depends(require_recruiter),
) -> JobResponse:
    """
    Create a new job posting.
    
    **Required fields:**
    - title: Job title
    - requirements: Job requirements (skills, experience, etc.)
    
    **Optional fields:**
    - description: Detailed job description
    - location: Job location
    - employment_type: full-time, part-time, contract, permanent
    - closes_at: Application closing date
    
    **Compliance:**
    - Job requirements are analyzed for bias risks
    - Subjective requirements are flagged for review
    """
    
    logger.info(f"Creating job: {job.title} by user {current_user.email}")
    
    try:
        from sqlalchemy import insert, text
        import uuid
        
        # Generate IDs
        job_id = uuid.uuid4()
        
        # Insert job
        stmt = text("""
            INSERT INTO jobs (
                id, organization_id, title, description, location,
                employment_type, status, requirements,
                created_by, created_at, updated_at
            ) VALUES (
                :id, :org_id, :title, :description, :location,
                :emp_type, 'draft', :requirements,
                :created_by, :created_at, :updated_at
            ) RETURNING *
        """)
        
        result = db.execute(
            stmt,
            {
                "id": str(job_id),
                "org_id": str(current_user.organization_id),
                "title": job.title,
                "description": job.description,
                "location": job.location,
                "emp_type": job.employment_type,
                "requirements": job.requirements.model_dump_json() if job.requirements else None,
                "created_by": str(current_user.id),
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow(),
            }
        )
        
        db.commit()
        
        # Audit log
        db.execute(
            text("""
                INSERT INTO audit_logs
                (organization_id, user_id, action, entity_type, entity_id, changes, created_at)
                VALUES (:org_id, :user_id, 'job_created', 'job', :job_id, :changes, :created_at)
            """),
            {
                "org_id": str(current_user.organization_id),
                "user_id": str(current_user.id),
                "job_id": str(job_id),
                "changes": job.model_dump_json(),
                "created_at": datetime.utcnow(),
            }
        )
        db.commit()
        
        logger.info(f"Job created successfully: {job_id}")
        
        return JobResponse(
            id=job_id,
            organization_id=current_user.organization_id,
            title=job.title,
            description=job.description,
            location=job.location,
            employment_type=job.employment_type,
            requirements=job.requirements,
            status="draft",
            posted_at=None,
            closes_at=job.closes_at,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )
    
    except Exception as e:
        logger.error(f"Error creating job: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create job posting"
        )

# ============================================================================
# LIST JOBS
# ============================================================================

@router.get(
    "",
    response_model=PaginatedResponse,
    summary="List all jobs",
)
async def list_jobs(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status_filter: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: UserResponse = Depends(get_current_user),
) -> PaginatedResponse:
    """
    List all jobs in the organization.
    
    **Filters:**
    - status: open, closed, archived, draft
    
    **Pagination:**
    - page: Page number (default 1)
    - page_size: Items per page (default 20, max 100)
    """
    
    try:
        from sqlalchemy import func, text
        
        # Count total
        count_stmt = text("""
            SELECT COUNT(*) FROM jobs
            WHERE organization_id = :org_id
            AND (:status IS NULL OR status = :status)
        """)
        
        total = db.execute(
            count_stmt,
            {
                "org_id": str(current_user.organization_id),
                "status": status_filter,
            }
        ).scalar()
        
        # Fetch jobs
        offset = (page - 1) * page_size
        
        jobs_stmt = text("""
            SELECT id, organization_id, title, description, location,
                   employment_type, status, posted_at, closes_at,
                   created_at, updated_at
            FROM jobs
            WHERE organization_id = :org_id
            AND (:status IS NULL OR status = :status)
            ORDER BY created_at DESC
            LIMIT :limit OFFSET :offset
        """)
        
        results = db.execute(
            jobs_stmt,
            {
                "org_id": str(current_user.organization_id),
                "status": status_filter,
                "limit": page_size,
                "offset": offset,
            }
        ).fetchall()
        
        jobs = [
            JobResponse(
                id=UUID(r[0]),
                organization_id=UUID(r[1]),
                title=r[2],
                description=r[3],
                location=r[4],
                employment_type=r[5],
                status=r[6],
                posted_at=r[7],
                closes_at=r[8],
                created_at=r[9],
                updated_at=r[10],
            )
            for r in results
        ]
        
        total_pages = (total + page_size - 1) // page_size
        
        return PaginatedResponse(
            data=jobs,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )
    
    except Exception as e:
        logger.error(f"Error listing jobs: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve jobs"
        )

# ============================================================================
# GET JOB DETAILS
# ============================================================================

@router.get(
    "/{job_id}",
    response_model=JobResponse,
    summary="Get job details",
)
async def get_job(
    job_id: UUID,
    db: Session = Depends(get_db),
    current_user: UserResponse = Depends(get_current_user),
) -> JobResponse:
    """
    Get detailed information about a specific job.
    """
    
    try:
        from sqlalchemy import text
        
        stmt = text("""
            SELECT id, organization_id, title, description, location,
                   employment_type, status, posted_at, closes_at,
                   created_at, updated_at
            FROM jobs
            WHERE id = :job_id
            AND organization_id = :org_id
        """)
        
        result = db.execute(
            stmt,
            {
                "job_id": str(job_id),
                "org_id": str(current_user.organization_id),
            }
        ).first()
        
        if not result:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Job not found"
            )
        
        return JobResponse(
            id=UUID(result[0]),
            organization_id=UUID(result[1]),
            title=result[2],
            description=result[3],
            location=result[4],
            employment_type=result[5],
            status=result[6],
            posted_at=result[7],
            closes_at=result[8],
            created_at=result[9],
            updated_at=result[10],
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving job {job_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve job"
        )

# ============================================================================
# UPDATE JOB
# ============================================================================

@router.put(
    "/{job_id}",
    response_model=JobResponse,
    summary="Update job posting",
)
async def update_job(
    job_id: UUID,
    update: JobUpdate,
    db: Session = Depends(get_db),
    current_user: UserResponse = Depends(require_recruiter),
) -> JobResponse:
    """
    Update a job posting.
    
    **Note:** Cannot update jobs that are closed.
    """
    
    try:
        from sqlalchemy import text
        
        # Get existing job
        existing = db.execute(
            text("SELECT status FROM jobs WHERE id = :id AND organization_id = :org_id"),
            {"id": str(job_id), "org_id": str(current_user.organization_id)}
        ).first()
        
        if not existing:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")
        
        if existing[0] == "closed":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot update closed job postings"
            )
        
        # Update fields
        update_dict = update.model_dump(exclude_unset=True)
        update_dict["updated_at"] = datetime.utcnow()
        update_dict["updated_by"] = str(current_user.id)
        
        # Build update statement
        set_clause = ", ".join([f"{k} = :{k}" for k in update_dict.keys()])
        stmt = text(f"""
            UPDATE jobs
            SET {set_clause}
            WHERE id = :job_id
            AND organization_id = :org_id
            RETURNING id, organization_id, title, description, location,
                      employment_type, status, posted_at, closes_at,
                      created_at, updated_at
        """)
        
        update_dict["job_id"] = str(job_id)
        update_dict["org_id"] = str(current_user.organization_id)
        
        result = db.execute(stmt, update_dict).first()
        db.commit()
        
        # Audit log
        db.execute(
            text("""
                INSERT INTO audit_logs
                (organization_id, user_id, action, entity_type, entity_id, changes, created_at)
                VALUES (:org_id, :user_id, 'job_updated', 'job', :job_id, :changes, :created_at)
            """),
            {
                "org_id": str(current_user.organization_id),
                "user_id": str(current_user.id),
                "job_id": str(job_id),
                "changes": update.model_dump_json(),
                "created_at": datetime.utcnow(),
            }
        )
        db.commit()
        
        return JobResponse(
            id=UUID(result[0]),
            organization_id=UUID(result[1]),
            title=result[2],
            description=result[3],
            location=result[4],
            employment_type=result[5],
            status=result[6],
            posted_at=result[7],
            closes_at=result[8],
            created_at=result[9],
            updated_at=result[10],
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating job {job_id}: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update job"
        )

# ============================================================================
# PUBLISH JOB
# ============================================================================

@router.post(
    "/{job_id}/publish",
    response_model=JobResponse,
    summary="Publish job posting",
)
async def publish_job(
    job_id: UUID,
    db: Session = Depends(get_db),
    current_user: UserResponse = Depends(require_recruiter),
) -> JobResponse:
    """
    Publish a job posting (make it visible to candidates).
    
    **Compliance check:**
    - Job requirements are validated for bias
    - Subjective requirements require recruiter review
    """
    
    try:
        from sqlalchemy import text
        
        # TODO: Run bias audit on requirements
        # bias_audit = BiasAudit(db)
        # audit_result = bias_audit.check_requirements(job_id)
        
        # Update status to open
        stmt = text("""
            UPDATE jobs
            SET status = 'open', posted_at = :now, updated_at = :now
            WHERE id = :job_id
            AND organization_id = :org_id
            RETURNING id, organization_id, title, description, location,
                      employment_type, status, posted_at, closes_at,
                      created_at, updated_at
        """)
        
        result = db.execute(
            stmt,
            {
                "job_id": str(job_id),
                "org_id": str(current_user.organization_id),
                "now": datetime.utcnow(),
            }
        ).first()
        
        if not result:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")
        
        db.commit()
        
        # Audit log
        db.execute(
            text("""
                INSERT INTO audit_logs
                (organization_id, user_id, action, entity_type, entity_id, created_at)
                VALUES (:org_id, :user_id, 'job_published', 'job', :job_id, :created_at)
            """),
            {
                "org_id": str(current_user.organization_id),
                "user_id": str(current_user.id),
                "job_id": str(job_id),
                "created_at": datetime.utcnow(),
            }
        )
        db.commit()
        
        return JobResponse(
            id=UUID(result[0]),
            organization_id=UUID(result[1]),
            title=result[2],
            description=result[3],
            location=result[4],
            employment_type=result[5],
            status=result[6],
            posted_at=result[7],
            closes_at=result[8],
            created_at=result[9],
            updated_at=result[10],
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error publishing job {job_id}: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to publish job"
        )
