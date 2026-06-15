package com.news.newsservices.repository;

import org.springframework.data.jpa.repository.JpaRepository;

import com.news.newsservices.models.Article;

public interface ArticleRepository extends JpaRepository<Article, Long> {
}