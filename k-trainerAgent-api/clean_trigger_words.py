"""
清理标注文件中的触发词前缀
用于清理之前错误添加到标注文件中的触发词
"""
from pathlib import Path
import sys


def clean_trigger_word(txt_file: Path, trigger_word: str = "zimg_char_role_001") -> bool:
    """
    从标注文件中移除触发词前缀
    
    Args:
        txt_file: 标注文件路径
        trigger_word: 要移除的触发词
        
    Returns:
        是否进行了清理
    """
    try:
        content = txt_file.read_text(encoding='utf-8').strip()
        
        # 检查是否以触发词开头
        prefix = f"{trigger_word}, "
        if content.startswith(prefix):
            # 移除触发词前缀
            clean_content = content[len(prefix):]
            txt_file.write_text(clean_content, encoding='utf-8')
            print(f"✅ 清理: {txt_file.name}")
            print(f"   之前: {content[:60]}...")
            print(f"   之后: {clean_content[:60]}...")
            return True
        else:
            print(f"⏭️  跳过: {txt_file.name} (没有触发词前缀)")
            return False
            
    except Exception as e:
        print(f"❌ 错误: {txt_file.name} - {str(e)}")
        return False


def main():
    """主函数"""
    print("=" * 60)
    print("清理标注文件中的触发词前缀")
    print("=" * 60)
    print()
    
    # 默认项目路径（相对于 k-trainerAgent）
    default_base = Path(__file__).parent.parent / "k-trainer" / "datasets" / "projects"
    
    selected_projects = []
    
    # 如果提供了命令行参数，使用指定路径
    if len(sys.argv) > 1:
        project_path = Path(sys.argv[1])
        if project_path.exists():
            selected_projects = [project_path]
        else:
            print(f"❌ 项目路径不存在: {project_path}")
            return
    else:
        # 列出所有项目
        if not default_base.exists():
            print(f"❌ 项目目录不存在: {default_base}")
            print()
            print("用法: python clean_trigger_words.py [项目路径]")
            print("示例: python clean_trigger_words.py d:/k-trainer/datasets/projects/proj_8bb0144f")
            return
        
        projects = [p for p in default_base.iterdir() if p.is_dir() and p.name.startswith("proj_")]
        
        if not projects:
            print("❌ 未找到任何项目")
            print(f"项目目录: {default_base}")
            return
        
        print("📂 找到以下项目:")
        for i, proj in enumerate(projects, 1):
            print(f"   {i}. {proj.name}")
        print()
        
        # 让用户选择
        try:
            choice = input("请选择要清理的项目编号 (或按 Enter 清理所有项目): ").strip()
            
            if choice == "":
                # 清理所有项目
                selected_projects = projects
            else:
                idx = int(choice) - 1
                if 0 <= idx < len(projects):
                    selected_projects = [projects[idx]]
                else:
                    print("❌ 无效的选择")
                    return
        except (ValueError, KeyboardInterrupt):
            print("\n❌ 已取消")
            return
    
    # 询问触发词
    print()
    trigger_word = input("请输入要移除的触发词 [默认: zimg_char_role_001]: ").strip()
    if not trigger_word:
        trigger_word = "zimg_char_role_001"
    
    print()
    print(f"🎯 触发词: {trigger_word}")
    print()
    
    # 处理选中的项目
    total_cleaned = 0
    total_files = 0
    
    for project in selected_projects:
        print(f"📦 处理项目: {project.name}")
        print("-" * 60)
        
        # 查找 10_Role_001 目录
        role_dir = project / "10_Role_001"
        if not role_dir.exists():
            print(f"⚠️  未找到 10_Role_001 目录")
            print()
            continue
        
        # 处理所有 .txt 文件
        txt_files = list(role_dir.glob("*.txt"))
        
        if not txt_files:
            print("⚠️  未找到任何 .txt 文件")
            print()
            continue
        
        print(f"找到 {len(txt_files)} 个标注文件")
        print()
        
        cleaned = 0
        for txt_file in txt_files:
            if clean_trigger_word(txt_file, trigger_word):
                cleaned += 1
            total_files += 1
        
        print()
        print(f"✅ {project.name}: 清理了 {cleaned}/{len(txt_files)} 个文件")
        print()
        
        total_cleaned += cleaned
    
    # 总结
    print("=" * 60)
    print(f"🎉 完成！共处理 {total_files} 个文件，清理了 {total_cleaned} 个文件")
    print("=" * 60)


if __name__ == "__main__":
    main()
