package com.news.newsservices.controller;

import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.web.bind.annotation.CrossOrigin;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import com.news.newsservices.models.Article;
import com.news.newsservices.service.ArticleService;

@RestController
@RequestMapping("/articles")
@CrossOrigin("*")
public class ArticleController {

    @Autowired
    private ArticleService service;

    @PostMapping("/add")
    public Article addArticle(@RequestBody Article article) {
        return service.saveArticle(article);
    }
}