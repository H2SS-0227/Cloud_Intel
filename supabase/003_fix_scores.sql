-- ============================================
-- Cloud Intel - 评分系统修复补丁
-- 在 Supabase SQL Editor 中全选复制粘贴执行
-- ============================================

-- 1. 给 scored_news.news_id 添加唯一约束（upsert 需要）
ALTER TABLE scored_news ADD CONSTRAINT scored_news_news_id_unique UNIQUE (news_id);

-- 2. 插入评分种子数据
INSERT INTO scored_news (news_id, rank_position, composite_score, confidence_level, geo_frequency_score, source_authority_score, platform_exposure_score, target_alignment_score, info_value_score, cross_validated, weights_snapshot)
VALUES
-- Google Gemini 3 - 官方博客，高GEO，高权威，高曝光
('news_20260414_001', 1, 92.35, '极高可信', 95.0, 95.0, 93.0, 86.0, 88.0, false,
 '{"geo_frequency":0.15,"source_authority":0.30,"platform_exposure":0.15,"target_alignment":0.25,"info_value":0.15}'),

-- AWS AI营收 - 官方新闻稿，高权威，高曝光
('news_20260409_002', 2, 89.50, '极高可信', 92.0, 95.0, 88.0, 85.0, 85.0, false,
 '{"geo_frequency":0.15,"source_authority":0.30,"platform_exposure":0.15,"target_alignment":0.25,"info_value":0.15}'),

-- 云计算集体涨价 - 多厂商，高对齐度
('news_20260409_001', 3, 87.20, '极高可信', 88.0, 79.5, 83.0, 95.0, 88.0, false,
 '{"geo_frequency":0.15,"source_authority":0.30,"platform_exposure":0.15,"target_alignment":0.25,"info_value":0.15}'),

-- 微软MAI - 科技媒体，高曝光
('news_20260402_002', 4, 84.75, '高可信', 86.0, 79.5, 80.0, 82.0, 85.0, false,
 '{"geo_frequency":0.15,"source_authority":0.30,"platform_exposure":0.15,"target_alignment":0.25,"info_value":0.15}'),

-- 腾讯混元3.0 - 高对齐度（腾讯云相关）
('news_20260413_001', 5, 82.40, '高可信', 78.0, 79.5, 75.0, 92.0, 78.0, false,
 '{"geo_frequency":0.15,"source_authority":0.30,"platform_exposure":0.15,"target_alignment":0.25,"info_value":0.15}'),

-- 阿里Qwen模型 - 技术媒体
('news_20260410_001', 6, 80.15, '高可信', 82.0, 59.5, 73.0, 88.0, 85.0, false,
 '{"geo_frequency":0.15,"source_authority":0.30,"platform_exposure":0.15,"target_alignment":0.25,"info_value":0.15}'),

-- 豆包Token突破 - 科技媒体
('news_20260402_001', 7, 78.90, '高可信', 80.0, 79.5, 68.0, 90.0, 70.0, false,
 '{"geo_frequency":0.15,"source_authority":0.30,"platform_exposure":0.15,"target_alignment":0.25,"info_value":0.15}'),

-- 阿里云涨价 - 官网一手信息
('news_20260415_001', 8, 76.25, '高可信', 72.0, 95.0, 58.0, 88.0, 55.0, true,
 '{"geo_frequency":0.15,"source_authority":0.30,"platform_exposure":0.15,"target_alignment":0.25,"info_value":0.15}'),

-- 华为盘古开源 - 技术媒体
('news_20260413_002', 9, 72.60, '高可信', 68.0, 59.5, 55.0, 82.0, 75.0, false,
 '{"geo_frequency":0.15,"source_authority":0.30,"platform_exposure":0.15,"target_alignment":0.25,"info_value":0.15}'),

-- 百度文心5.0 - 官网来源
('news_20260412_001', 10, 68.35, '中等可信', 55.0, 95.0, 43.0, 80.0, 55.0, false,
 '{"geo_frequency":0.15,"source_authority":0.30,"platform_exposure":0.15,"target_alignment":0.25,"info_value":0.15}'),

-- 火山引擎语音模型 - 科技媒体
('news_20260411_001', 11, 62.80, '中等可信', 52.0, 59.5, 45.0, 80.0, 50.0, false,
 '{"geo_frequency":0.15,"source_authority":0.30,"platform_exposure":0.15,"target_alignment":0.25,"info_value":0.15}')

ON CONFLICT (news_id) DO UPDATE SET
  rank_position = EXCLUDED.rank_position,
  composite_score = EXCLUDED.composite_score,
  confidence_level = EXCLUDED.confidence_level,
  geo_frequency_score = EXCLUDED.geo_frequency_score,
  source_authority_score = EXCLUDED.source_authority_score,
  platform_exposure_score = EXCLUDED.platform_exposure_score,
  target_alignment_score = EXCLUDED.target_alignment_score,
  info_value_score = EXCLUDED.info_value_score,
  cross_validated = EXCLUDED.cross_validated,
  weights_snapshot = EXCLUDED.weights_snapshot;

-- 3. 验证数据
SELECT cn.title, sn.composite_score, sn.confidence_level, sn.rank_position
FROM scored_news sn
JOIN cleaned_news cn ON cn.id = sn.news_id
ORDER BY sn.composite_score DESC;
