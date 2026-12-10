import logoFull from '../../assets/lexora-logo.png';
import logoWordmark from '../../assets/lexora-wordmark.png';
import logoLight from '../../assets/lexora-logo-light.png';

// light: koyu (navy) zeminler için beyaz versiyon
// tagline: "YAPAY ZEKA DESTEKLİ HUKUK ASİSTANI" yazılı tam logo (büyük alanlarda kullan)
const LexoraLogo = ({ className = 'h-12', light = false, tagline = false }) => {
  const src = light ? logoLight : tagline ? logoFull : logoWordmark;
  return <img src={src} alt="Lexora" className={`${className} w-auto object-contain`} draggable={false} />;
};

export default LexoraLogo;
