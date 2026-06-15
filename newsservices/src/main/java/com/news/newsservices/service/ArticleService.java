package com.news.newsservices.service;

import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;

import com.news.newsservices.models.Article;
import com.news.newsservices.repository.ArticleRepository;

@Service
public class ArticleService {

    @Autowired
    private ArticleRepository repo;

    public Article saveArticle(Article article) {
        return repo.save(article);
    }
}