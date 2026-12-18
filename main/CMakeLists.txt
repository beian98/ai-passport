# The baseline demo_*.c / ui_pixel* sources stay in the tree for their host tests but
# are not part of this application.
idf_component_register(
    SRCS "main.c"
         "news_pack.c"
         "news_nav.c"
         "news_ui.c"
         "../assets/fonts/news_font_16.c"
         "../assets/fonts/news_font_24b.c"
    INCLUDE_DIRS "."
    REQUIRES bsp esp_partition
    EMBED_FILES "../assets/fonts/news_font_16.bin"
                "../assets/fonts/news_font_24b.bin"
                "../assets/news/builtin_news.pack"
)
