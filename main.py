from fastapi import FastAPI, Depends,HTTPException,Query,status
from sqlalchemy import asc, desc
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
import models
from database import engine
from database import SessionLocal
from typing import Annotated, Literal, Optional
from fastapi.responses import JSONResponse


app = FastAPI()

Genre = Literal["action", "comedy", "drama", "thriller"]


class MovieCreate(BaseModel):
    movie_id: int = Field(..., gt=0)
    title: str = Field(..., max_length=100)
    director: str = Field(..., max_length=100)
    genre: Genre = Field(..., description="Genre of the movie")
    duration: int = Field(..., gt=0)
    rating: float = Field(..., ge=0, le=5)


class MovieUpdate(BaseModel):
    title: Optional[str] = Field(default=None)
    director: Optional[str] = Field(default=None)
    genre: Optional[Genre] = Field(default=None)
    duration: Optional[int] = Field(default=None, gt=0)
    rating: Optional[float] = Field(default=None, ge=0, le=5)

models.Base.metadata.create_all(bind=engine)




def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

db_dependency = Annotated[Session, Depends(get_db)]

@app.get("/movies/")
def read_movies(db: db_dependency):
    movies = db.query(models.Movies).all()
    return movies



@app.get("/movies/sort")
def sort_movies(
    sort_by: str = Query("rating"),
    order: str = Query("desc")
):
    db = SessionLocal()

    if sort_by not in ["duration", "rating"]:
        raise HTTPException(
            status_code=400,
            detail="sort_by must be duration or rating"
        )

    column = getattr(models.Movies, sort_by)

    if order == "asc":
        movies = db.query(models.Movies).order_by(asc(column)).all()
    else:
        movies = db.query(models.Movies).order_by(desc(column)).all()

    db.close()

    return movies



@app.get("/movies/{movie_id}")
def read_movie(db: db_dependency, movie_id: int):
    movie = db.query(models.Movies).filter(models.Movies.movie_id == movie_id).first()
    if movie is None:
        raise HTTPException(status_code=404, detail="Movie not found")
    return movie



@app.post("/create_movies/")
def create_movie(db: db_dependency, new_movie: MovieCreate):
    existing_movie = (
        db.query(models.Movies)
        .filter(models.Movies.movie_id == new_movie.movie_id)
        .first()
    )

    if existing_movie:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Movie with movie_id {new_movie.movie_id} already exists."
        )

    movie_model = models.Movies(**new_movie.model_dump())
    db.add(movie_model)
    db.commit()
    return JSONResponse(content={"message": "Movie created successfully"}, status_code=201) 




@app.put("/movies/{movie_id}")
def update_movie(db: db_dependency, movie_id: int, update_movie: MovieUpdate):
    movie = db.query(models.Movies).filter(models.Movies.movie_id == movie_id).first()
    if movie is None:
        raise HTTPException(status_code=404, detail="Movie not found")
    update_data = update_movie.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(movie, key, value)
    db.commit()
    return JSONResponse(content={"message": "Movie updated successfully"}, status_code=200)


@app.delete("/movies/{movie_id}")
def delete_movie(db: db_dependency, movie_id: int):
    movie = db.query(models.Movies).filter(models.Movies.movie_id == movie_id).first()
    if movie is None:
        raise HTTPException(status_code=404, detail="Movie not found")
    db.delete(movie)
    db.commit()
    return JSONResponse(content={"message": "Movie deleted successfully"}, status_code=200)

