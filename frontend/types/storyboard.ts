export type SceneResult = {
  scene_id: number;
  text: string;
  prompt: string;
  image_url: string;
};

export type StoryboardResponse = {
  storyboard: SceneResult[];
};
